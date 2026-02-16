from dateutil.relativedelta import relativedelta

from addons.web_editor.models.ir_qweb import DateTime
from odoo import models, fields, api, tools
from datetime import datetime, date, timedelta

from odoo.exceptions import ValidationError
from odoo.modules.module import get_module_resource
import base64
from odoo.tools.translate import _
from odoo.tools import float_round, UserError
import calendar
from ast import literal_eval

def get_years():
    year_list = []
    curr_year =int(date.today().strftime("%Y"))
    # for i in range(curr_year, 2045):
    while curr_year<=2045:
        year_list.append((str(curr_year),curr_year))
        curr_year = curr_year + 1
    return year_list

class ResCountry(models.Model):
    _inherit = 'res.country'

    code = fields.Char(
        string='Country Code', size=2, required=True,
        help='The ISO country code in two chars. \nYou can use this field for quick search.')

class CrmLead(models.Model):
    _name = 'crm.lead'
    _inherit = ['crm.lead', 'portal.mixin']

    @api.model
    def year_selection(self):
        year = 2020  # replace 2000 with your a start year
        year_list = []
        while year != 2051:  # replace 2030 with your end year
            year_list.append((str(year), str(year)))
            year += 1
        return year_list

    def get_year(self):
        return str(datetime.now().year)

    def copy_estimation(self):
        return {
            'res_model': 'copy.estimation.wizard',
            'type': 'ir.actions.act_window',
            'context': {'default_select_lead':self.id},
            'view_mode': 'form',
            'view_type': 'form',
            'view_id': self.env.ref("kg_flaroman.copy_estimation_wizard").id,
            'target': 'new'
        }

    @api.depends('line_ids')
    def _amount_all(self):
        """
        Compute the total amounts of the FO Get.
        """
        for order in self:
            amount_total = total_percentage =  0.0
            for line in order.line_ids:
                amount_total += line.forcaste_amount
                total_percentage += line.forcaste_percent
            order.update({
                'total_percentage': total_percentage,
                'amount_total': amount_total,
            })



    @api.depends('go_get','planned_revenue')
    def _compute_go_get_value(self):
        for data in self:
            data.go_get_value = 0
            if data.planned_revenue and data.go_get != 0:
                data.go_get_value = round((data.planned_revenue*data.go_get)/100)
            else:
                data.go_get_value = 0

    @api.model
    def notify_bid_date_exp(self):
        template_download_id = self.env.ref("kg_flaroman.bid_expiry_notification")
        user_ids = self.env['ir.config_parameter'].sudo().get_param('kg_flaroman.notification_user_ids')
        print("user_ids--->>",user_ids)
        close_date = datetime.today() + timedelta(days=2)
        lead = self.env['crm.lead'].search([('bid_date','=',close_date)])
        if len(lead) >0:
            content =''
            for ld in lead:
                content += '<tr><td width=30%>'+ld.name+'</td><td width=70%>'+str(ld.stage_id.name)+'</td></tr>'
            user_list = []
            for data in literal_eval(user_ids):
                users = self.env['res.users'].search([('id', '=', data)])
                user_list.append(users.partner_id.email)
            msg = '<p>Dear User,</p><br/>'
            msg +='Folowing CRM bid closing date, reach in 2 days:<br/><br/>'
            msg+='<table border=1 style=border-top:1px class=table table-bordered width=60%><tr><th width=70%>CRM</th><th width=30%>STAGE</th></tr>'
            msg+=content
            msg += '</table>'
            msg += '<br/><p style=font-size:10px;color:#dee2e6>This is an automated email from odoo ERP</p>'
            email_values = {
                'email_to': str(','.join(user_list)),
                'body_html': msg,
                }
            mail = lead[0].env['mail.template'].browse(template_download_id.id
                                                 ).send_mail(lead[0].id, email_values=email_values,
                                                             force_send=True)


    # @api.depends('fo_get','project_go')
    # def _compute_go_get(self):
    #     for data in self:
    #         if data.fo_get != 0 and data.project_go != 0:
    #             data.go_get = round((data.fo_get*data.project_go)/100)
    #         else:
    #             data.go_get_value = 0


    @api.constrains('line_ids.forcaste_percent')
    def _check_total_percentage(self):
        total_percentage = 0
        for rec in self:
            if rec.go_get_value != 0:
                for line in rec.line_ids:
                    total_percentage += line.forcaste_percent
                # if total_percentage < 100:
                #     raise UserError('Forecast award by Percentage is minor than 100')



    enquiry_number = fields.Char(string='Enquiry Number')
    lead_type = fields.Selection([('dubai','MTS Dubai'),('oman','MTS Oman'),('sea','FO SEA'),('dubai_india','MTS Dubai / FO SEA'),('india','FO India')],string='Lead',default='oman')
    project_status = fields.Char()
    quotation_type = fields.Selection([('opp', 'OPP'), ('firm', 'FIRM'), ('budget', 'Budget')],string='Type of Quote',default='budget')
    project_id = fields.Many2one('custom.project',string='Project')
    product_id = fields.Many2one('product.product', 'Package',required=True)
    flar_product_id = fields.Many2one('flare.product', 'Product',required=True)

    end_user = fields.Many2one('kg.end.user','End User')
    # client_name = fields.Many2one('kg.client','Client')
    street_1 = fields.Char('Street',related='end_user.street')
    street_2 = fields.Char('Street2',related='end_user.street2')
    zip_1 = fields.Char('Zip', change_default=True,related='end_user.zip')
    city_1 = fields.Char('City',related='end_user.city')
    state_id_1 = fields.Many2one("res.country.state",related='end_user.state_id', string='State')
    country_id_1 = fields.Many2one('res.country',related='end_user.country_id', string='Country')

    enquiry_date = fields.Date('Date Enquiry Received',required=True)
    bid_date = fields.Date('Bid Date')
    actual_bid_date = fields.Date('Actual Bid Date', default=fields.Date.context_today)

    bid_value = fields.Monetary('Bid Value',currency_field='currency_id',required=True)
    go_get = fields.Percent('GO Get',compute='_compute_go_get')
    go_get_value = fields.Float('GO Get value',compute='_compute_go_get_value',required=True)

    project_go = fields.Percent('Project Go',required=True,default=1, help="LEVEL   |   REQUIREMENT |   PERCENTAGE\n"
                "1,     PROSPECT with Basic Details |   10%\n"
                "2,     CONCEPT or Equivalent   |   25%\n"
                "3,	    FEED or Likes   |   50%\n"
                "4,     EPC	75, 4 FIRM RFQs   |   100%")
    fo_get = fields.Percent('FO Get',required=True,default=1, help="LEVEL   |   REQUIREMENT   |   PERCENTAGE\n"
                "1,     NO KNOWN DETAILS   |   10%\n"
                "2,     NO DETAILS 3 BIDDERS   |   25%\n"
                "3,     DETAILS 3 BIDDERS   |   35%\n"
                "4,     2 BIDDERS NO LEVERAGE   |   50%\n"
                "5,     2 BIDDERS LEVERAGE   |   75%\n"
                "6,     NON FORMAL CONFIRM   |   80%\n"
                "7,     FORMAL CONFIRMATION   |   95%\n")

    technical_clarification_type = fields.Selection([('empty','Empty'),('text','Text'),('attachment','Attachment')],required='True',string='Type of Technical Clarification',default='empty')
    technical_clarification = fields.Text('Technical Clarification')
    technical_document_ids = fields.Many2many('ir.attachment',  string="Technical Documents")
    tech_date = fields.Date('Technical Clarification Date')
    expected_delivery = fields.Integer('Expected delivery',required=True,default=1)
    date_type = fields.Selection([('week','Week'),('month','Month')],default='week')
    expected_award_date = fields.Date('Expected award date',required=True, default=fields.Date.context_today)
    month = fields.Selection([('01', 'January'), ('02', 'February'),
                              ('03', 'March'), ('04', 'April'),
                              ('05', 'May'), ('06', 'June'),
                              ('07', 'July'), ('08', 'August'),
                              ('09', 'September'), ('10', 'October'),
                              ('11', 'November'),('12', 'December')],string='Month',default='12')
    # year = fields.Selection(get_years(), string='Year', )
    year = fields.Selection(year_selection,string="Year",default=get_year,store=True)
    line_ids = fields.One2many('crm.lead.lines','lead_line_id',string='Forcast Award By')
    amount_total = fields.Monetary(string='Total FO Get',  readonly=True, compute='_amount_all', tracking=4)
    total_percentage = fields.Percent(string='Percentage Total',  readonly=True, compute='_amount_all',digits=(12,2))
    currency_id = fields.Many2one("res.currency", related='company_id.currency_id', string="Currency", readonly=True, required=True)
    estimation_count = fields.Integer('# Estimations', compute='_compute_estimation_count')

    scope_supply = fields.One2many('equipment.scope.supply','lead_line_id',string='Equipment / Scope Of Supply')
    office_branch = fields.Many2one('hr.branch',string='Office or Branch')
    currency_id = fields.Many2one('res.currency',string='Currency',required=True)
    support_user_id = fields.Many2one('res.users',string='Tech support',required=False)
    direct = fields.Boolean(default='True')
    local_bid_value = fields.Monetary('Expected Revenue', currency_field='currency_id', tracking=True)

    priority = fields.Selection([
                        ('0', 'Very Low'),
                        ('1', 'Low'),
                        ('2', 'Medium'),
                        ('3', 'High'),
                        ('4', 'Very High'),
                        ('5', 'Excellent'),
                        ], string='Priority', index=True)

    compute_current_forecast_amount = fields.Float('Current Forecast Amount', compute='_compute_current_forecast_amount')
    compute_future_forecast_amount = fields.Float('Future Forecast Amount', compute='_compute_current_forecast_amount')
    compute_quoted_opportunities_count = fields.Float('Quoted Opportunities', compute='_compute_opportunities_count')
    compute_to_bid_opportunities_count = fields.Float('To Bid Opportunities', compute='_compute_opportunities_count')
    compute_firm_opportunities_count = fields.Float('Firm Opportunities', compute='_compute_opportunities_count')
    compute_total_firm_opportunities_count = fields.Float('Firm Opportunities', compute='_compute_opportunities_count')

    current_forecast_amount = fields.Float('Current Forecast Amount', related='compute_current_forecast_amount', store=True)
    future_forecast_amount = fields.Float('Future Forecast Amount', related='compute_future_forecast_amount', store=True)
    quoted_opportunities_count = fields.Float('Quoted Opportunities', related='compute_quoted_opportunities_count', store=True)
    to_bid_opportunities_count = fields.Float('To Bid Opportunities', related='compute_to_bid_opportunities_count', store=True)
    firm_opportunities_count = fields.Float('Firm Opportunities', related='compute_firm_opportunities_count', store=True)
    total_firm_opportunities_count = fields.Float('Firm Opportunities', related='compute_total_firm_opportunities_count', store=True)
    go_get_value_report = fields.Float('Go Get Value Report', related='go_get_value',
                                            store=True)
    is_tq = fields.Boolean(related='stage_id.tq')
    won_status = fields.Selection([
        ('won', 'Won'),
        ('lost', 'Lost'),
        ('pending', 'Pending'),
    ], string='Is Won', compute='_compute_won_status')
    won_status_related = fields.Selection(string='Is Won Related', related='won_status', store=True)

    @api.depends('active', 'probability')
    def _compute_won_status(self):
        for lead in self:
            if lead.stage_id.is_won:
                lead.won_status = 'won'
            elif lead.stage_id.lost:
                lead.won_status = 'lost'
            else:
                lead.won_status = 'pending'


    @api.onchange('currency_id','local_bid_value')
    def convert_to_comapny_currency(self):
        for rec in self:
            if rec.currency_id and rec.local_bid_value:
                rec.planned_revenue = rec.currency_id.compute(rec.local_bid_value, rec.company_id.currency_id)
                print("insuide-------------->>>",rec.bid_value)


    @api.depends('project_go', 'fo_get')
    def _compute_go_get(self):
        for lead in self:
            lead.go_get = (lead.project_go * lead.fo_get)/100

    @api.depends('planned_revenue')
    def _compute_avg_go_get(self):
        for rec in self:
            rec.compute_go_get = 0
            if rec.quotation_type == 'firm':
                rec.compute_go_get = rec.planned_revenue


    @api.depends('quotation_type','partner_id','type')
    def _compute_opportunities_count(self):
        for team in self:
            team.compute_quoted_opportunities_count = 0
            team.compute_to_bid_opportunities_count = 0
            team.compute_firm_opportunities_count = 0
            team.compute_total_firm_opportunities_count = 0
            if team.type == 'opportunity':
                if team.quotation_type != 'opp' and (team.stage_id.tq or team.stage_id.submitted or team.stage_id.closing):
                    team.compute_quoted_opportunities_count = 1
                if team.quotation_type != 'opp' and (team.stage_id.new or team.stage_id.in_progress):
                    team.compute_to_bid_opportunities_count = 1
                if team.quotation_type == 'firm' and (team.stage_id.in_progress or team.stage_id.tq or team.stage_id.submitted or team.stage_id.closing):
                    team.compute_firm_opportunities_count = 1
                if team.quotation_type == 'firm':
                    team.compute_total_firm_opportunities_count = 1

    @api.depends('line_ids','partner_id','quotation_type')
    def _compute_current_forecast_amount(self):
        curr_year = int(date.today().strftime("%Y"))
        for each in self:
            print(each.name)
            current_forecast_amount = 0
            future_forecast_amount = 0
            for line in each.line_ids:
                if line.forcaste_year1 == str(curr_year):
                    current_forecast_amount += line.forcaste_amount
                elif int(line.forcaste_year1) > curr_year:
                    future_forecast_amount += line.forcaste_amount
            each.compute_current_forecast_amount = current_forecast_amount
            each.compute_future_forecast_amount = future_forecast_amount

    def button_action_onchange_year(self):
        for each in self:
            each.onchange_year()

    @api.constrains('date_type','expected_delivery','year','month')
    def onchange_year(self):
        for each in self:
            next_month = int(each.month)
            year = int(each.year)
            award_date =  date(year, next_month, 1)
            last_award_date_weeks = award_date + relativedelta(weeks=each.expected_delivery)
            last_award_date_months = award_date + relativedelta(months=each.expected_delivery)

            if str(each.year) == str(last_award_date_weeks.year) and  each.date_type == 'week': #*******If last award date is same year as start year*******
                each.line_ids.unlink()
                self.env['crm.lead.lines'].create({'lead_line_id': each.id, 'forcaste_year1': str(each.year), 'forcaste_percent': 100})
            elif str(each.year) == str(last_award_date_months.year) and  each.date_type == 'month': #*******If last award date is same year as start year*******
                each.line_ids.unlink()
                self.env['crm.lead.lines'].create({'lead_line_id': each.id, 'forcaste_year1': str(each.year), 'forcaste_percent': 100})

            else: #*******If last award date is not same year as start year*******
                sum_percentage = 0
                next_month = int(each.month)
                year = int(each.year)
                start_date =  date(year, 12, 31)
                award_date =  date(year, next_month, 1)

                each.line_ids.unlink()

                if each.date_type == 'month':
                    remaining_week_months = start_date.month - award_date.month + 1
                    last_award_date = award_date + relativedelta(months=each.expected_delivery)
                    if start_date.month == award_date.month:
                        remaining_week_months = 1
                else:
                    remaining_week_months = (start_date-award_date).days / 7
                    last_award_date = award_date + relativedelta(weeks=each.expected_delivery)

                curr_perc = (remaining_week_months/each.expected_delivery) * 100
                if abs(curr_perc) != 0:
                    self.env['crm.lead.lines'].create({'lead_line_id': each.id, 'forcaste_year1': str(each.year), 'forcaste_percent': abs(curr_perc)})
                sum_percentage += curr_perc

                year_list = []
                next_year_date = award_date + relativedelta(years=1)
                next_year = int(next_year_date.strftime("%Y"))
                while next_year <= int(last_award_date.year):
                    year_list.append((str(next_year)))
                    next_year = next_year + 1

                if len(year_list) != 0:
                    curr_date = award_date
                    for each1 in year_list:
                        first_date = date(int(each1), 1, 1)
                        curr_date = curr_date + relativedelta(years=1)

                        if each.date_type == 'month':
                            if curr_date.year != int(year_list[-1]):
                                remaining_week_months = 12
                            else:
                                remaining_week_months = last_award_date.month - first_date.month
                        else:
                            remaining_week_months = (365 + calendar.isleap(int(each1))) / 7

                        if curr_date.year == int(year_list[-1]):
                            year_perc = 100 - sum_percentage
                        else:
                            year_perc = (remaining_week_months / each.expected_delivery) * 100
                        sum_percentage += year_perc
                        if abs(year_perc) != 0:
                            self.env['crm.lead.lines'].create({'lead_line_id': each.id,  'forcaste_year1': str(each1), 'forcaste_percent': abs(year_perc)})

    @api.onchange('stage_id')
    def _stage_onchange(self):
        if self.stage_id.is_won:
            self.fo_get = 100

    @api.constrains('line_ids')
    def _onchange_forcaste_percent(self):
        for each in self:
            ttl_percentage = sum(line.forcaste_percent for line in each.line_ids)
            if ttl_percentage > 100:
                raise ValidationError('Total forecast percentage cannot exceed above 100%...')
            elif ttl_percentage < 100:
                raise ValidationError('Total forecast percentage cannot be below 100%...')
            # else:
            #     lead_line_last = self.env['crm.lead.lines'].search([('lead_line_id', '=', self.id)],order="forcaste_year1 desc",limit=1)
            #     each.year = lead_line_last.forcaste_year1
            #     each.direct = False
            #     each.month = '12'

    # @api.constrains('month','year')
    # def check_expected_award_date(self):
    #     for each in self:
    #         if each.date_type=='week':
    #             expected_date = date.today() + timedelta(days=(7*each.expected_delivery))
    #             if each.year and each.year > expected_date.strftime("%Y"):
    #                 raise ValidationError('Please select a year before %s ...' %expected_date.strftime("%Y"))
    #             if each.year and  each.month > expected_date.strftime("%m"):
    #                 raise ValidationError('Please select a month before %s ...' %expected_date.strftime("%B"))
    #         if each.date_type=='month':
    #             expected_date = date.today() + relativedelta(months=each.expected_delivery )
    #             if each.year and  each.year > expected_date.strftime("%Y"):
    #                 raise ValidationError('Please select a year before %s ...' %expected_date.strftime("%Y"))
    #             if each.year and  each.month > expected_date.strftime("%m"):
    #                 raise ValidationError('Please select a month before %s ...' %expected_date.strftime("%B"))


    def _compute_estimation_count(self):
        estimation_data = self.env['crm.estimation'].read_group([('opportunity_id', 'in', self.ids)], ['opportunity_id'], ['opportunity_id'])
        mapped_data = {m['opportunity_id'][0]: m['opportunity_id_count'] for m in estimation_data}
        for lead in self:
            lead.estimation_count = 0
            lead.estimation_count = mapped_data.get(lead.id, 0)

    # @api.onchange('stage_id')
    # def stage_id_nchange(self):
    #     if self.stage_id.tq:
    #         crm_id = self._origin
    #         followers = self.env['mail.followers'].search(
    #             [('res_id', '=',crm_id.id), ('res_model', '=', 'crm.lead')])
    #         user_list = []
    #         for follow in followers:
    #             user_list.append(follow.partner_id.email)
    #         template_download_id = self.env.ref("kg_flaroman.stage_qt_notification")
    #         msg = '<p>Dear User,</p><br/>'
    #         msg += 'The CRM:<b>' + self.name + '</b> TQ is received<br/><br/>'
    #         msg += '<p style=font-size:11px;color:#dee2e6>This is an automated email from odoo ERP</p>'
    #         email_values = {
    #             'email_to':str(','.join(user_list)),
    #             'body_html': msg,
    #         }
    #         mail = self.env['mail.template'].browse(template_download_id.id)
    #         attach = []
    #         messages_crm = self.env["mail.message"].search(
    #             ["&", ("res_id", "=", crm_id.id), ("model", "=", "crm.lead")])
    #         for ms in messages_crm:
    #             for att in ms.attachment_ids:
    #                 attach.append(att.id)
    #         mail.attachment_ids = [(6, 0, attach)]
    #         mail.send_mail(crm_id.id, email_values=email_values,
    #                        force_send=True)
    def get_receipt(self):
        user_ids = self.env['ir.config_parameter'].sudo().get_param('kg_flaroman.notification_user_ids')
        user_list = []
        if user_ids:
            for data in literal_eval(user_ids):
                users = self.env['res.users'].search([('id', '=', data)])
                user_list.append(users.partner_id.email)
        return user_list

    def action_quotation_send(self):
        self.ensure_one()
        attach = []
        messages_crm = self.env["mail.message"].search(
            ["&", ("res_id", "=", self.id), ("model", "=", "crm.lead")])
        for ms in messages_crm:
            for att in ms.attachment_ids:
                attach.append(att.id)
        template_id = self.env.ref("kg_flaroman.stage_qt_notification").id
        lang = self.env.context.get('lang')
        user_ids = self.env['ir.config_parameter'].sudo().get_param('kg_flaroman.notification_user_ids')
        user_list = []
        if user_ids:
            for data in literal_eval(user_ids):
                users = self.env['res.users'].search([('id', '=', data)])
                user_list.append(users.partner_id.id)
        template = self.env['mail.template'].browse(template_id)
        template.attachment_ids = [(6, 0, attach)]
        if template.lang:
            lang = template._render_template(template.lang, 'crm.lead', self.ids[0])
        ctx = {
            'default_model': 'crm.lead',
            'default_res_id': self.ids[0],
            'default_use_template': bool(template_id),
            'default_template_id': template_id,
            'default_partner_ids':user_list,
            'default_composition_mode': 'comment',
            'mark_so_as_sent': True,
            'custom_layout': "mail.mail_notification_paynow",
            'force_email': True,
            # 'model_description': self.with_context(lang=lang).type_name,
        }
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'views': [(False, 'form')],
            'view_id': False,
            'target': 'new',
            'context': ctx,
        }

    @api.model
    def create(self, vals):
        result = super(CrmLead, self).create(vals)
        user_ids = self.env['ir.config_parameter'].sudo().get_param('kg_flaroman.notification_user_ids')
        followers = self.env['mail.followers'].search(
            [('res_id', '=', result.id), ('res_model', '=', 'crm.lead')])
        for follow in followers:
            follow.sudo().unlink()
        for data in literal_eval(user_ids):
            users = self.env['res.users'].search([('id', '=', data)])
            reg = {
                'res_id': result.id,
                'res_model': 'crm.lead',
                'partner_id': users.partner_id.id,
            }

            self.env['mail.followers'].create(reg)

        year = int(date.today().strftime("%y"))
        if result.end_user:
            code = result.end_user.country_id.code
        else:
            code = result.country_id.code
        seq = self.env['ir.sequence'].next_by_code('crm.enquiry') or '/'
        result.enquiry_number =  str(seq) + '-Q-FO-' + str(code) + '-' + str(year)
        if vals.get('team_id'):
            for each in result.team_id.member_ids:
                result.add_follower(each)
                # result.message_subscribe(partner_ids=result.partner_id.ids)
                result.message_subscribe(partner_ids=each.partner_id.ids)
        return result

    def write(self, vals):
        if vals.get('bid_date'):
            template_download_id = self.env.ref("kg_flaroman.bid_expiry_notification")
            user_ids = self.env['ir.config_parameter'].sudo().get_param('kg_flaroman.notification_user_ids')
            user_list = []
            for data in literal_eval(user_ids):
                users = self.env['res.users'].search([('id', '=', data)])
                user_list.append(users.partner_id.email)
            date_from = datetime.strptime(str(self.bid_date), "%Y-%m-%d").strftime("%d/%m/%Y")
            date_to = datetime.strptime(str(vals.get('bid_date')), "%Y-%m-%d").strftime("%d/%m/%Y")
            msg = '<p>Dear User,</p></br>'
            msg += 'The following CRM bid date is changed.</br>Name: <b>'+ self.name+'</b><br/>date: from <b>'+str(date_from)+'</b> to <b>'+str(date_to)+'</b></br>'
            msg += '<br/><p style=font-size:10px;color:#dee2e6>This is an automated email from odoo ERP</p>'
            email_values = {
                'email_to': str(','.join(user_list)),
                'body_html': msg,
                }
            mail = self.env['mail.template'].browse(template_download_id.id
                                                           ).send_mail(self.id, email_values=email_values,
                                                                       force_send=True)

        if vals.get('website'):
            vals['website'] = self.env['res.partner']._clean_website(vals['website'])
        # stage change: update date_last_stage_update
        if 'stage_id' in vals:
            vals['date_last_stage_update'] = fields.Datetime.now()
            stage_id = self.env['crm.stage'].browse(vals['stage_id'])
            # if stage_id.is_won:
            #     vals.update({'probability': 100})
        # Only write the 'date_open' if no salesperson was assigned.
        if vals.get('user_id') and 'date_open' not in vals and not self.mapped('user_id'):
            vals['date_open'] = fields.Datetime.now()
        # stage change with new stage: update probability and date_closed
        if vals.get('probability', 0) >= 100 or not vals.get('active', True):
            vals['date_closed'] = fields.Datetime.now()
        elif 'probability' in vals:
            vals['date_closed'] = False
        if vals.get('user_id') and 'date_open' not in vals:
            vals['date_open'] = fields.Datetime.now()

        write_result = super(CrmLead, self).write(vals)
        if vals.get('team_id'):
            for each in self.team_id.member_ids:
                self.add_follower(each)
                # self.message_subscribe(partner_ids=self.partner_id.ids)
                self.message_subscribe(partner_ids=each.partner_id.ids)

        # Compute new automated_probability (and, eventually, probability) for each lead separately
        if self._should_update_probability(vals):
            self._update_probability()
        self._check_total_percentage()
        return write_result


    def add_follower(self, member_id):
        member = self.env['res.users'].browse(member_id)
        for each in member:
            self.message_subscribe(partner_ids=each.id.partner_id.ids)

    def _update_probability(self):
        lead_probabilities = self.sudo()._pls_get_naive_bayes_probabilities()
        for lead in self:
            if lead.id in lead_probabilities:
                lead_proba = lead_probabilities[lead.id]
                proba_vals = {'automated_probability': lead_proba}
                if tools.float_compare(lead.probability, lead.automated_probability, 2) == 0:
                    proba_vals['probability'] = 0
                super(CrmLead, lead).write(proba_vals)
        return


    def action_create_estimation(self):
        delivery = False
        line = {'product': self.flar_product_id.id}
        lines = [[0, 0, line]]
        if self.date_type == 'week':
            delivery = self.expected_delivery
        return {
            "type": "ir.actions.act_window",
            "res_model": "crm.estimation",
            "views": [[False, "form"]],
            "view_mode": 'form',
            "context": {
                'default_opportunity_id': self.id,
                'default_client': self.end_user.id,
                'default_company_id': self.partner_id.id,
                'default_description': self.project_id.id,
                'default_base_currency_id': self.currency_id.id,
                'default_location': self.street,
                'default_delivery_quote': delivery,
                'default_total_weeks_needed': delivery,
                'default_flaroman_prdt_id': lines,
             },
        }



    def action_estimate_own(self):
        # action = self.env.ref('kg_majees.crm_estimation_tree_majees').read()[0]
        estimations = self.env['crm.estimation'].search([('opportunity_id', '=', self.id)])
        for each in estimations:
            return {
                'name': _('Estimation'),
                'view_mode': 'form',
                'res_model': 'crm.estimation',
                'type': 'ir.actions.act_window',
                'views': [[False, 'tree'],[False, 'form']],
                'res_id': each.id,
                'context': {
                    'search_default_opportunity_id': self.id,
                 },
                }

    @api.model
    def archive_opportunity(self):
        current_date = datetime.today().strftime('%Y-%m-%d')

        current_date_strng = fields.Datetime.from_string(current_date)
        days_before = current_date_strng - timedelta(days=761)
        opp = self.env['crm.lead'].search([('type', '=', 'opportunity')])
        for rec in opp:
            edited_date = rec.write_date.date()
            today = days_before.date()

            if edited_date <= today:
                rec.action_archive()

class LeadLine(models.Model):
    _name = 'crm.lead.lines'
    _description = 'FO Get Values'

    lead_line_id = fields.Many2one('crm.lead')
    integer_year = fields.Integer(default=lambda x:int(x.forcaste_year1))
    forcaste_year = fields.Selection(get_years(),string='Year')
    forcaste_year1 = fields.Char(string='Year',required=True)
    forcaste_percent = fields.Percent('Percentage',required=True,default=1, digits=(12,3))
    forcaste_amount = fields.Monetary(compute='_compute_forcast_amount',string='Amount')
    currency_id = fields.Many2one("res.currency", related='lead_line_id.currency_id', string="Currency", readonly=True,
                                  required=True)

    # def get_integer_year(self):
    #     for each in self:
    #         each.integer_year = int(each.forcaste_year1)

    @api.depends('forcaste_percent','lead_line_id.go_get_value')
    def _compute_forcast_amount(self):
        for data in self:
            data.forcaste_amount = 0
            if data.lead_line_id.go_get_value and data.forcaste_percent:
                data.forcaste_amount =(data.lead_line_id.go_get_value * data.forcaste_percent)/100
            else:
                data.forcaste_amount = 0

class HrDepartment(models.Model):
    _inherit = 'hr.department'

    number_of_hours = fields.Float('Number of Hours')


# class ProjectProject(models.Model):
#     _inherit = 'project.project'
#
#     team_id = fields.Many2one('crm.team')

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    quotation_type = fields.Selection([('technical', 'Technical'),('non_technical', 'Commercial')],default='technical',string="Quotation Type",tracking=True,readonly=1)
    estimation_id = fields.Many2one('crm.estimation')
    team_id = fields.Many2one('crm.team')
    revision_number = fields.Char('Revision Number')
    active = fields.Boolean('Active',default=True)
    earlier_revisions_summ_sale_ids = fields.One2many('earlier.revision.summary','earlier_revisions_obj_sale')
    contract_no = fields.Char(string='Contract No:')
    new_currency_id = fields.Many2one('res.currency',string='Convert to Currency')
    currency_id = fields.Many2one('res.currency',string='Base Currency')
    conversion_rate = fields.Float('Conversion Rate',compute="check_currency_id",digits=(16,3))
    amount_total_converted = fields.Float('Converted Total',compute="check_amount_total_converted",digits=(16,3))

    state = fields.Selection([
        ('draft', 'Draft'),
        ('approve', 'Approved'),
        ('approve_by_manager', 'Approved by Manager'),
        ('approve_by_ceo', 'Approved by CEO'),
        ('quotation', 'Quotation'),
        ('sent', 'Quotation Sent'),
        ('sale', 'Sales Order'),
        ('done', 'Locked'),
        ('cancel', 'Cancelled'),
        ], string='Status', readonly=True, copy=False, index=True, tracking=3, default='draft')

    @api.onchange('currency_id')
    def check_currency_id(self):
        for est in self:
            curr_obj = self.env['res.currency.rate'].search([('currency_id', '=', est.new_currency_id.id)],limit=1)
            est.conversion_rate = curr_obj.rate

    def check_amount_total_converted(self):
        for each in self:
            each.amount_total_converted = 0
            if each.conversion_rate != 0:
                each.amount_total_converted = each.amount_total / each.conversion_rate

    def approve(self):
        for each in self:
            each.state = 'approve'

    def approve_by_manager(self):
        for each in self:
            if each.amount_total <= 50000:
                each.state = 'quotation'
            else:
                each.state = 'approve_by_ceo'

    def approve_by_ceo(self):
        for each in self:
            each.state = 'quotation'



class CrmTeam(models.Model):
    _inherit = 'crm.team'


    member_ids = fields.Many2many(
        'res.users', string='Channel Members', check_company=True,
        domain=lambda self: [('groups_id', 'in', self.env.ref('base.group_user').id)],
        )


# class AccountAnalyticLine(models.Model):
#     _inherit = 'account.analytic.line'

    # # project_quotation = fields.Selection([('project', 'Project'),('rfq', 'RFQ')],default='project',string="Project/RFQ",tracking=True)
    # # rfq_id = fields.Many2one('sale.order',string='RFQ')
    # department_id = fields.Many2one('hr.department',string='Department',related='employee_id.department_id')
    # team_id = fields.Many2one('crm.team')
    # project_name = fields.Char('Project')
    # # team_id = fields.Many2one('crm.team',compute='_get_team_id')
    # department_hours = fields.Float('Department Hours', related='department_id.number_of_hours')
    # progress = fields.Float("Progress", compute='_compute_progress_hours', store=True, group_operator="avg", help="Display progress of current task.")
    # state = fields.Selection([('draft', 'Draft'),('approved', 'Approved')],default='draft',string="Status",tracking=True)
    # remarks = fields.Char('Remarks')
    #
    # @api.depends('unit_amount', 'department_hours')
    # def _compute_progress_hours(self):
    #     for line in self:
    #         if (line.unit_amount > 0.0):
    #             total_hours = line.unit_amount
    #             if total_hours > line.department_hours:
    #                 line.progress = 100
    #             else:
    #                 line.progress = round(100.0 * total_hours / line.department_hours, 2)
    #         else:
    #             line.progress = 0.0
    #
    # # def _get_team_id(self):
    # #     for each in self:
    # #         if each.project_quotation == 'project':
    # #             each.team_id = each.project_id.team_id
    # #         if each.project_quotation == 'rfq':
    # #             each.team_id = each.rfq_id.team_id
    #
    #
    # def approve_account_analytic_line(self):
    #     for each in self:
    #         each.state = 'approved'
    #         mail_content = "  Hello  " + each.employee_id.name + ",<br> "  + "The timesheet  " + \
    #                        str(each.name) + "is approved."
    #         main_content = {
    #             'subject': _('Timesheet Approval - %s') % (each.name),
    #             'author_id': self.env.user.partner_id.id,
    #             'body_html': mail_content,
    #             'email_to': each.employee_id.work_email,
    #         }
    #         self.env['mail.mail'].create(main_content).send()
    #         mail_content = "  Sir, The timesheet of  " + each.employee_id.name + ",<br> "  + "named " + \
    #                        str(each.name) + "is approved."
    #         main_content = {
    #             'subject': _('Timesheet Approval - %s') % (each.name),
    #             'author_id': self.env.user.partner_id.id,
    #             'body_html': mail_content,
    #             'email_to': each.department_id.manager_id.work_email,
    #         }
    #         self.env['mail.mail'].create(main_content).send()
    #
    #
    # def write(self, vals):
    #     if vals.get('unit_amount') and self.progress > 90 and self.state == 'draft':
    #         raise ValidationError('Timesheet need to be approved to proceed further...')
    #     write_result = super(AccountAnalyticLine, self).write(vals)
    #     return write_result
    #


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    raw_material = fields.Boolean(string='Raw Material')
    default_code = fields.Char('Internal Reference', index=True, copy=False)
    raw_material_ids = fields.Many2many('product.product', 'prod_raw_rel', 'product_id', 'raw_material_id', domain = "[('raw_material','=',True)]", string='Raw Materials')

    @api.constrains('default_code')
    def _check_default_code(self):
        for each in self:
            product_template_count = self.env['product.template'].search_count([('default_code', '=', each.default_code),('id','!=',each.id)])
            # if product_template_count > 0:
            #     raise ValidationError('Exists ! Already a internal reference exists in this name')



class ProductProduct(models.Model):
    _inherit = 'product.product'

    flare_id = fields.Many2one('flare.subproduct')
    product_id = fields.Many2one('product.product')
    default_code = fields.Char('Internal Reference', index=True, copy=False)


    @api.constrains('default_code')
    def _check_default_code(self):
        for each in self:
            product_template_count = self.env['product.product'].search_count([('default_code', '=', each.default_code),('id','!=',each.id)])
            # if product_template_count > 0:
            #     raise ValidationError('Exists ! Already a internal reference exists in this name')



class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    estimation_id = fields.Many2one('crm.estimation', string='Opportunity')
    conversion_rate = fields.Float('Conversion Rate',compute="check_currency_id",digits=(16,3),invisible=1)
    amount_total_converted = fields.Float('Converted Sub Total',compute="check_amount_total_converted",digits=(16,3))


    def check_currency_id(self):
        for line in self:
            curr_obj = self.env['res.currency.rate'].search([('currency_id', '=', line.order_id.new_currency_id.id)],limit=1)
            line.conversion_rate = curr_obj.rate


    def check_amount_total_converted(self):
        for each in self:
            each.amount_total_converted = 0
            if each.conversion_rate != 0:
                each.amount_total_converted = each.price_subtotal / each.conversion_rate


class Branch(models.Model):
    _name = 'hr.branch'
    _description = 'Branch'

    name = fields.Char('Name')


class EquipmentScopeSupply(models.Model):
    _name = 'equipment.scope.supply'
    _description = 'Equipment Scope Supply'

    name = fields.Text('Name')
    lead_line_id = fields.Many2one('crm.lead')

class LeadStage(models.Model):
    _inherit = 'crm.stage'

    tq = fields.Boolean('TQ', default=False,copy=False)
    new = fields.Boolean('New', default=False,copy=False)
    in_progress = fields.Boolean('In Progress', default=False,copy=False)
    submitted = fields.Boolean('Submitted', default=False,copy=False)
    closing = fields.Boolean('Closing', default=False,copy=False)
    hold = fields.Boolean('Hold', default=False,copy=False)
    lost = fields.Boolean('Lost', default=False,copy=False)
    declined = fields.Boolean('Declined', default=False,copy=False)

    @api.constrains('tq')
    def tq_uniq(self):
        stage = self.env['crm.stage'].search([('tq','=',True)])
        if len(stage) >1:
            raise UserError('Two stage can not have TQ')




