#-*- coding: utf-8 -*-

from odoo import models, fields, api, _
from datetime import datetime
from addons.web_editor.models.ir_qweb import DateTime
from odoo import models, fields, api, tools
from datetime import datetime, date

from odoo.exceptions import ValidationError
from odoo.modules.module import get_module_resource
import base64
from odoo.tools.translate import _
from odoo.tools import float_round, UserError

class Estimation(models.Model):
    _name = 'crm.estimation'
    _description = 'Estimation'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    def _check_product_1(self):
        return self.env['product.template'].search([('name', '=', 'FLARE BURNER DIAMETER (INCHES)'),('default_code', '=', 'FBD')], limit=1).id

    def _check_product_2(self):
            return self.env['product.template'].search([('name', '=', 'AIR ASSIST DIAMETER (INCHES)'),('default_code', '=', 'AAD')], limit=1).id

    def _check_product_3(self):
            return self.env['product.template'].search([('name', '=', 'FLARE BURNER LENGTH (FEET)'),('default_code', '=', 'FBL')], limit=1).id

    @api.depends('flaroman_prdt_id')
    def _amount_all(self):
        """
        Compute the equipment total amounts.
        """
        for order in self:
            amount_total = total_percentage = 0.0
            for line in order.flaroman_prdt_id:
                amount_total += line.cost
            order.update({
                'equipment_tot': amount_total,
            })

    @api.depends('draft_rate_per_hr','hour_week_project','total_weeks_needed')
    def _design_drafting(self):
        """
        Compute the Design Drafting Rate.
        """
        for order in self:
            order.design_drafting = order.draft_rate_per_hr * order.hour_week_project * order.total_weeks_needed

    @api.depends('percentage_usage_pm','delivery_quote','project_cost_per_month',
                 'add_qaqc_charge','oh_cost_per_month','percentage_oh','total_cost_oh_contribution',
                 'project_contigency_percentage','net_profit_margin_percentage','project_contigency_total',
                 'finance_cost_percentage','agent_sales_commission_percentage','conversion_rate',
                 'negotition_margin_percentage','pdo_training_fund_percentage')
    def _pm_pe_qaqc(self):
        """
        Compute the PM Rate.
        Compute the OH contribution Rate.
        Compute the Project Contigency Rate.
        Compute the Net Profit Margin Rate.
        """

        for order in self:
            order.pm_pe_qaqc = (order.project_cost_per_month * (order.delivery_quote/4) * (order.percentage_usage_pm/100)) + (order.add_qaqc_charge * (50/100)*(order.delivery_quote/4))
            order.oh_contribution_charge = (order.oh_cost_per_month * (order.delivery_quote/4) * (order.percentage_oh/100))
            order.total_cost_oh_contribution = (order.pm_pe_qaqc + order.structural_cost + order.equipment_tot + order.design_drafting) + order.oh_contribution_charge
            order.project_contigency = (order.total_cost_oh_contribution/(1-(order.project_contigency_percentage/100)))-order.total_cost_oh_contribution
            order.project_contigency_total = order.project_contigency + order.total_cost_oh_contribution
            order.net_profit_margin = (order.project_contigency_total/(1-(order.net_profit_margin_percentage/100)))-order.project_contigency_total
            order.net_profit_margin_total = order.net_profit_margin + order.project_contigency_total
            order.finance_cost = (order.sub_total/(1-(order.finance_cost_percentage/100)))-order.sub_total
            order.finance_cost_total = order.finance_cost + order.net_profit_margin_total
            order.agent_sales_commission = (order.finance_cost_total / (1 - (order.agent_sales_commission_percentage / 100))) - order.finance_cost_total
            order.agent_sales_commission_total = order.agent_sales_commission + order.finance_cost_total
            order.negotition_margin = (order.agent_sales_commission_total / (1 - (order.negotition_margin_percentage / 100))) - order.agent_sales_commission_total
            order.negotition_margin_total = order.agent_sales_commission_total + order.negotition_margin
            order.pdo_training_fund = (order.negotition_margin_total / (1 - (order.pdo_training_fund_percentage / 100))) - order.negotition_margin_total
            order.pdo_training_fund_total = order.negotition_margin_total + order.pdo_training_fund
            order.total_selling_price = order.pdo_training_fund_total

            order.equipment_tot_perc = 0
            order.structural_cost_perc = 0
            order.design_drafting_perc = 0
            order.pm_pe_qaqc_perc = 0
            order.project_mngmt_perc_ttl = 0
            order.oh_contribution_charge_perc = 0
            order.project_contigency_perc = 0
            order.net_profit_margin_perc = 0
            order.finance_cost_perc = 0
            order.agent_sales_commission_perc = 0
            order.negotition_margin_perc = 0
            order.pdo_training_fund_perc = 0

            order.ttl_perc = 0

            if order.total_selling_price > 0:
                order.equipment_tot_perc = (order.equipment_tot/order.total_selling_price)*100
                order.structural_cost_perc = (order.structural_cost/order.total_selling_price)*100
                order.design_drafting_perc = ((order.draft_rate_per_hr * order.hour_week_project * order.total_weeks_needed)/order.total_selling_price)*100
                order.pm_pe_qaqc_perc = (order.pm_pe_qaqc/order.total_selling_price)*100
                order.project_mngmt_perc_ttl = (order.design_drafting_perc + order.structural_cost_perc + order.pm_pe_qaqc_perc)
                order.oh_contribution_charge_perc = (order.oh_contribution_charge/order.total_selling_price)*100
                order.project_contigency_perc = (order.project_contigency/order.total_selling_price)*100
                order.net_profit_margin_perc = (order.net_profit_margin/order.total_selling_price)*100
                order.finance_cost_perc = (order.finance_cost/order.total_selling_price)*100
                order.agent_sales_commission_perc = (order.agent_sales_commission/order.total_selling_price)*100
                order.negotition_margin_perc = (order.negotition_margin/order.total_selling_price)*100
                order.pdo_training_fund_perc = (order.pdo_training_fund/order.total_selling_price)*100

                order.ttl_perc = order.equipment_tot_perc + order.project_mngmt_perc_ttl + order.oh_contribution_charge_perc + \
                    order.project_contigency_perc + order.net_profit_margin_perc + order.finance_cost_perc + order.agent_sales_commission_perc + \
                    order.negotition_margin_perc + order.pdo_training_fund_perc

            if order.conversion_rate:
                order.bid_price = order.total_selling_price/order.conversion_rate


    @api.depends('pm_pe_qaqc','structural_cost','equipment_tot','design_drafting',)
    def _subtotal(self):
        """
        Compute the subtotal.
        """
        for order in self:
            order.sub_total = order.pm_pe_qaqc + order.structural_cost + order.equipment_tot + order.design_drafting


    name = fields.Char( required=True, copy=False, readonly=True, index=True,
                          default=lambda self: ('New'),string='Estimation Ref No.')
    client = fields.Many2one('kg.end.user',string='Delivery To')
    location = fields.Char('End User Location')
    opportunity_id = fields.Many2one('crm.lead',string='Opportunity')
    date_deadline = fields.Date(string='Date')
    description = fields.Many2one('custom.project',string='Description')
    estimation_revision = fields.Char('Estimation Revision')
    note = fields.Text('Note')
    delivery_quote = fields.Integer('Delivery Quoted in Weeks')
    date_type = fields.Selection([('week', 'Week'), ('month', 'Month')], default='week')
    base_currency_id = fields.Many2one('res.currency',string='Base Currency')
    currency_id = fields.Many2one('res.currency',string='Convert to Currency')
    percentage_usage_pm = fields.Percent('Percentage Usage of PM team')
    percentage_oh = fields.Percent('Percentage OH Contribution')
    equipment_tot = fields.Float('Equipment total',compute='_amount_all',digits=(16,3))
    structural_cost = fields.Float('Structural Engg. Cost')
    design_drafting = fields.Float('Design Drafting', compute='_design_drafting',digits=(16,3))
    pm_pe_qaqc = fields.Float('PM (PM, PE, QAQC, DCC)',compute='_pm_pe_qaqc',digits=(16,3))
    project_cost_per_month = fields.Float('Project Team Cost Per Month')
    oh_cost_per_month = fields.Float('OH Cost Per Month')
    charge_out_rate_per_hr = fields.Float('Charge Out Rate/hr')
    add_qaqc_charge = fields.Float('Additional QA/QC Person Cost')
    oh_contribution_charge = fields.Float('Flaroman OH Contribution',compute='_pm_pe_qaqc',digits=(16,3))
    total_cost_oh_contribution = fields.Float('Total Cost Including OH Contribution',compute='_pm_pe_qaqc',store=True,digits=(16,3))
    hour_week_project = fields.Float('Hours Per Week on This Project')
    draft_rate_per_hr = fields.Float('Drafting Per Hour Rate')
    total_weeks_needed = fields.Float('Total weeks Needed')
    project_contigency = fields.Float('Project Contingency',compute='_pm_pe_qaqc',digits=(16,3))
    project_contigency_total = fields.Float('Subtotal',compute='_pm_pe_qaqc',store=True,digits=(16,3))
    project_contigency_percentage = fields.Percent('Project Contingency')
    net_profit_margin = fields.Float('Net Profit margin',compute='_pm_pe_qaqc',digits=(16,3))
    net_profit_margin_total = fields.Float('Subtotal',compute='_pm_pe_qaqc',store=True,digits=(16,3))
    net_profit_margin_percentage = fields.Percent('Net Profit margin')
    finance_cost = fields.Float('Finance Cost',compute='_pm_pe_qaqc',store=True,digits=(16,3))
    finance_cost_total = fields.Float('Subtotal',compute='_pm_pe_qaqc',store=True,digits=(16,3))
    finance_cost_percentage = fields.Percent('Finance Cost')
    agent_sales_commission = fields.Float('Agents Commission + Sales Commission',compute='_pm_pe_qaqc',store=True,digits=(16,3))
    agent_sales_commission_total = fields.Float('Subtotal',compute='_pm_pe_qaqc',store=True,digits=(16,3))
    agent_sales_commission_percentage = fields.Percent('Agents Commission + Sales Commission')
    negotition_margin = fields.Float('Negotiation Margin',compute='_pm_pe_qaqc',store=True,digits=(16,3))
    negotition_margin_total = fields.Float('Subtotal',compute='_pm_pe_qaqc',store=True,digits=(16,3))
    negotition_margin_percentage = fields.Percent('Negotiation Margin')
    pdo_training_fund = fields.Float('PDO Training Funds',compute='_pm_pe_qaqc',store=True,digits=(16,3))
    pdo_training_fund_total = fields.Float('Subtotal',compute='_pm_pe_qaqc',store=True,digits=(16,3))
    pdo_training_fund_percentage = fields.Percent('PDO Training Funds')
    total_selling_price = fields.Float('Total Selling Price',compute='_pm_pe_qaqc',store=True,digits=(16,3))
    conversion_rate = fields.Float('Conversion Rate',compute="check_currency_id",digits=(16,3))
    bid_price = fields.Float('BID Price',compute='_pm_pe_qaqc',store=True,digits=(16,3))

    sub_total = fields.Float('SUBTOTAL',compute='_subtotal',store=True,digits=(16,3))

    custom_duty = fields.Percent('Custom Duty %')
    custom_amount = fields.Float('Custom Duty')


    product_1 = fields.Many2one('product.template',default=_check_product_1,readonly=True)
    ap_qty_1 = fields.Float('Qty',copy=True)
    hp_qty_1 = fields.Float('Qty',copy=True)
    product_2 = fields.Many2one('product.template',default=_check_product_2,readonly=True)
    ap_qty_2 = fields.Float('Qty',copy=True)
    hp_qty_2 = fields.Float('Qty',copy=True)
    product_3 = fields.Many2one('product.template',default=_check_product_3,readonly=True)
    ap_qty_3 = fields.Float('Qty',copy=True)
    hp_qty_3 = fields.Float('Qty',copy=True)
    # product_4 = fields.Many2one('product.template')
    # product_5 = fields.Many2one('product.template')


    flaroman_prdt_id = fields.One2many('estimation.product.lines','estimation_id','Summary',copy=True)

    ap_flare_tip_ids1 = fields.One2many('ap.flare.tip1','estimation_id',copy=True)
    ap_flare_tip_ids2 = fields.One2many('ap.flare.tip2','estimation_id',copy=True)
    ap_flare_tip_ids3 = fields.One2many('ap.flare.tip3','estimation_id',copy=True)
    ap_flare_tip_ids4 = fields.One2many('ap.flare.tip4','estimation_id',copy=True)

    hp_flare_tip_ids1 = fields.One2many('hp.flare.tip1','estimation_id',copy=True)
    hp_flare_tip_ids2 = fields.One2many('hp.flare.tip2','estimation_id',copy=True)
    hp_flare_tip_ids3 = fields.One2many('hp.flare.tip3','estimation_id',copy=True)
    hp_flare_tip_ids4 = fields.One2many('hp.flare.tip4','estimation_id',copy=True)

    ap_blower_ids1 = fields.One2many('ap.blower1','estimation_id',copy=True)
    ap_blower_ids2 = fields.One2many('ap.blower2','estimation_id',copy=True)
    ap_blower_ids3 = fields.One2many('ap.blower3','estimation_id',copy=True)
    ap_blower_ids4 = fields.One2many('ap.blower4','estimation_id',copy=True)
    ap_blower_ids5 = fields.One2many('ap.blower5','estimation_id',copy=True)
    ap_blower_ids6 = fields.One2many('ap.blower6','estimation_id',copy=True)
    ap_blower_ids7 = fields.One2many('ap.blower7','estimation_id',copy=True)
    ap_blower_ids8 = fields.One2many('ap.blower8','estimation_id',copy=True)

    hp_blower_ids1 = fields.One2many('hp.blower1','estimation_id',copy=True)
    hp_blower_ids2 = fields.One2many('hp.blower2','estimation_id',copy=True)
    hp_blower_ids3 = fields.One2many('hp.blower3','estimation_id',copy=True)
    hp_blower_ids4 = fields.One2many('hp.blower4','estimation_id',copy=True)
    hp_blower_ids5 = fields.One2many('hp.blower5','estimation_id',copy=True)
    hp_blower_ids6 = fields.One2many('hp.blower6','estimation_id',copy=True)
    hp_blower_ids7 = fields.One2many('hp.blower7','estimation_id',copy=True)
    hp_blower_ids8 = fields.One2many('hp.blower8','estimation_id',copy=True)

    ap_icp_ids1 = fields.One2many('ap.icp1','estimation_id',copy=True)
    ap_icp_ids2 = fields.One2many('ap.icp2','estimation_id',copy=True)
    ap_icp_ids3 = fields.One2many('ap.icp3','estimation_id',copy=True)
    ap_icp_ids4 = fields.One2many('ap.icp4','estimation_id',copy=True)
    ap_icp_ids5 = fields.One2many('ap.icp5','estimation_id',copy=True)

    stand_skid_ids = fields.One2many('stands.skids','estimation_id',copy=True)

    pilot_misc_ids1 = fields.One2many('pilot.misc1','estimation_id',copy=True)
    pilot_misc_ids2 = fields.One2many('pilot.misc2','estimation_id',copy=True)
    pilot_misc_ids3 = fields.One2many('pilot.misc3','estimation_id',copy=True)
    pilot_misc_ids4 = fields.One2many('pilot.misc4','estimation_id',copy=True)
    pilot_misc_ids5 = fields.One2many('pilot.misc5','estimation_id',copy=True)
    pilot_misc_ids6 = fields.One2many('pilot.misc6','estimation_id',copy=True)

    hp_pilot_ids1 = fields.One2many('hp.pilot1','estimation_id',copy=True)
    hp_pilot_ids2 = fields.One2many('hp.pilot2','estimation_id',copy=True)
    hp_pilot_ids3 = fields.One2many('hp.pilot3','estimation_id',copy=True)
    hp_pilot_ids4 = fields.One2many('hp.pilot4','estimation_id',copy=True)
    hp_pilot_ids5 = fields.One2many('hp.pilot5','estimation_id',copy=True)
    hp_pilot_ids6 = fields.One2many('hp.pilot6','estimation_id',copy=True)
    hp_pilot_ids7 = fields.One2many('hp.pilot7','estimation_id',copy=True)
    hp_pilot_ids8 = fields.One2many('hp.pilot8','estimation_id',copy=True)

    ap_pilot_ids1 = fields.One2many('ap.pilot1','estimation_id',copy=True)
    ap_pilot_ids2 = fields.One2many('ap.pilot2','estimation_id',copy=True)
    ap_pilot_ids3 = fields.One2many('ap.pilot3','estimation_id',copy=True)
    ap_pilot_ids4 = fields.One2many('ap.pilot4','estimation_id',copy=True)
    ap_pilot_ids5 = fields.One2many('ap.pilot5','estimation_id',copy=True)
    ap_pilot_ids6 = fields.One2many('ap.pilot6','estimation_id',copy=True)
    ap_pilot_ids7 = fields.One2many('ap.pilot7','estimation_id',copy=True)
    ap_pilot_ids8 = fields.One2many('ap.pilot8','estimation_id',copy=True)

    pdo_instruments_ids1 = fields.One2many('pdo.instruments1','estimation_id',copy=True)
    pdo_instruments_ids2 = fields.One2many('pdo.instruments2','estimation_id',copy=True)
    pdo_instruments_ids3 = fields.One2many('pdo.instruments3','estimation_id',copy=True)
    pdo_instruments_ids4 = fields.One2many('pdo.instruments4','estimation_id',copy=True)

    guy_wire_package_ids = fields.One2many('guy.wire.package','estimation_id',copy=True)
    acwl_ids = fields.One2many('main.acwl','estimation_id',copy=True)
    ir_monitor_ids = fields.One2many('ir.monitors','estimation_id',copy=True)

    crate_shipping_ids1 = fields.One2many('crate.shipping1','estimation_id',copy=True)
    crate_shipping_ids2 = fields.One2many('crate.shipping2','estimation_id',copy=True)
    crate_shipping_ids3 = fields.One2many('crate.shipping3','estimation_id',copy=True)
    crate_shipping_ids4 = fields.One2many('crate.shipping4','estimation_id',copy=True)
    crate_shipping_ids5 = fields.One2many('crate.shipping5','estimation_id',copy=True)

    flare_stack_ids1 = fields.One2many('flare.stack1','estimation_id',copy=True)
    flare_stack_ids2 = fields.One2many('flare.stack2','estimation_id',copy=True)
    flare_stack_ids3 = fields.One2many('flare.stack3','estimation_id',copy=True)

    rev = fields.Boolean('Revision')
    org_est_id = fields.Many2one('crm.estimation', 'Original Estimation')
    company_id = fields.Many2one('res.partner', 'Client')

    ap_flare_tip_ttl = fields.Float(compute='_get_ap_flare_tip_ttl',digits=(16,3))
    hp_flare_tip_ttl = fields.Float(compute='_get_hp_flare_tip_ttl',digits=(16,3))
    ap_blower_ttl = fields.Float(compute='_get_ap_blower_ttl',digits=(16,3))
    hp_blower_ttl = fields.Float(compute='_get_hp_blower_ttl',digits=(16,3))
    ap_icp_ttl = fields.Float(compute='_get_ap_icp_ttl',digits=(16,3))
    stand_skid_ttl = fields.Float(compute='_get_stand_skid_ttl',digits=(16,3))
    pilot_misc_ttl = fields.Float(compute='_get_pilot_misc_ttl',digits=(16,3))
    hp_pilot_ttl = fields.Float(compute='_get_hp_pilot_ttl',digits=(16,3))
    ap_pilot_ttl = fields.Float(compute='_get_ap_pilot_ttl',digits=(16,3))
    pdo_instruments_ttl = fields.Float(compute='_get_pdo_instruments_ttl',digits=(16,3))
    guy_wire_package_ttl = fields.Float(compute='_get_guy_wire_package_ttl',digits=(16,3))
    acwl_ttl = fields.Float(compute='_get_acwl_ttl',digits=(16,3))
    ir_monitor_ttl = fields.Float(compute='_get_ir_monitor_ttl',digits=(16,3))
    crate_shipping_ttl = fields.Float(compute='_get_crate_shipping_ttl',digits=(16,3))
    flare_stack_ttl = fields.Float(compute='_get_flare_stack_ttl',digits=(16,3))

    equipment_tot_perc = fields.Float('Equipment total[%]',compute='_pm_pe_qaqc',digits=(16,3))
    structural_cost_perc = fields.Float('Structural Engg. Cost[%]',compute='_pm_pe_qaqc',digits=(16,3))
    design_drafting_perc = fields.Float('Design Drafting[%]',compute='_pm_pe_qaqc',digits=(16,3))
    pm_pe_qaqc_perc = fields.Float('PM (PM, PE, QAQC, DCC)[%]',compute='_pm_pe_qaqc',digits=(16,3))
    project_mngmt_perc_ttl = fields.Float(compute='_pm_pe_qaqc',digits=(16,3))
    oh_contribution_charge_perc = fields.Float('Flaroman OH Contribution[%]',compute='_pm_pe_qaqc',digits=(16,3))
    project_contigency_perc = fields.Float('Project Contingency[%]',compute='_pm_pe_qaqc',digits=(16,3))
    net_profit_margin_perc = fields.Float('Net Profit Margin[%]',compute='_pm_pe_qaqc',digits=(16,3))
    finance_cost_perc = fields.Float('Finance Cost[%]',compute='_pm_pe_qaqc',digits=(16,3))
    agent_sales_commission_perc = fields.Float('Agents Commission + Sales Commission[%]',compute='_pm_pe_qaqc',digits=(16,3))
    negotition_margin_perc = fields.Float('Negotiation Margin[%]',compute='_pm_pe_qaqc',digits=(16,3))
    pdo_training_fund_perc = fields.Float('PDO Training Funds[%]',compute='_pm_pe_qaqc',digits=(16,3))
    ttl_perc = fields.Float('Total[%]',compute='_pm_pe_qaqc',digits=(16,3))

    state = fields.Selection([('draft', 'Draft'),('approved', 'Approved')],default='draft',string="Status",tracking=True)
    quotation_type = fields.Selection([('technical', 'Technical'),('non_technical', 'Commercial')],default='non_technical',string="Quotation Type",tracking=True)
    quotation_count = fields.Integer(compute='_compute_sale_data', string="Number of Quotations")
    order_ids = fields.One2many('sale.order', 'estimation_id', string='Orders',copy=True)

    earlier_revisions_summ_ids = fields.One2many('earlier.revision.summary','earlier_revisions_obj',copy=True)

    ttl_flare_price = fields.Monetary(string='Total Flare Package Price',digits=(16,3))
    warranty_additional = fields.Monetary(string='Warranty for additional 6months',digits=(16,3))
    ladder_price = fields.Monetary(string='Ladders and Platforms for 35m stack',digits=(16,3))
    ttl_ir_price = fields.Monetary(string='IR main flame monitor',digits=(16,3))
    ttl_startup_price = fields.Monetary(string='Total Price for Startup / Commissioning Spare Parts',digits=(16,3))
    ttl_spare_price = fields.Monetary(string='Two Year Operational Spare Parts Package Price',digits=(16,3))
    ttl_day_rate_price = fields.Monetary(string='Day rate for Technician (10 hour day onsite)',digits=(16,3))
    ttl_hour_rate_price = fields.Monetary(string='Hour rate for Technician (After 10 hour day)',digits=(16,3))
    ttl_day_rate_public_price = fields.Monetary(string='Day rate for Technician (10 hour day for public Holiday )',digits=(16,3))

    copy1 = fields.Boolean(default=False)

    def _compute_sale_data(self):
        for est in self:
            quotation_cnt = 0
            for order in est.order_ids:
                if order.state in ('draft', 'sent'):
                    quotation_cnt += 1
            est.quotation_count = quotation_cnt

    @api.onchange('currency_id')
    def check_currency_id(self):
        for est in self:
            curr_obj = self.env['res.currency.rate'].search([('currency_id', '=', est.currency_id.id)],limit=1)
            est.conversion_rate = curr_obj.rate


    def action_view_sale_quotation(self):
        action = self.env.ref('sale.action_quotations_with_onboarding').read()[0]
        action['context'] = {
            'search_default_draft': 1,
            'default_partner_id': self.client.id,
            'default_estimation_id': self.id
        }
        action['domain'] = [('estimation_id', '=', self.id), ('state', 'in', ['draft', 'sent'])]
        quotations = self.mapped('order_ids').filtered(lambda l: l.state in ('draft', 'sent'))
        if len(quotations) == 1:
            action['views'] = [(self.env.ref('sale.view_order_form').id, 'form')]
            action['res_id'] = quotations.id
        return action

    @api.constrains('delivery_quote','total_weeks_needed')
    def check_delivery_quote(self):
        for each in self:
            if float(each.delivery_quote) > float(each.total_weeks_needed):
                raise ValidationError('Delivery Quoted in Weeks should not be greater than Total weeks Needed...')

    def action_approve_estimation(self):
        for est in self:
            est.state = 'approved'


    def action_sale_quotations_new(self):
        action = self.env.ref("sale_crm.sale_action_quotations_new").read()[0]
        order_lines = [(5, 0, 0)]
        order_obj = self.env['sale.order'].create({
            'estimation_id': self.id,
            'revision_number': self.estimation_revision,
            'quotation_type': self.quotation_type,
            'new_currency_id': self.currency_id.id,
            'partner_id': self.client.id,
            'team_id': self.opportunity_id.team_id.id,
            'campaign_id': self.opportunity_id.campaign_id.id,
            'medium_id': self.opportunity_id.medium_id.id,
            'origin': self.opportunity_id.name,
            'source_id': self.opportunity_id.source_id.id,
            'company_id': self.opportunity_id.company_id.id or self.env.company.id,
            'tag_ids': self.opportunity_id.tag_ids.ids,
        })
        for line in self.ap_flare_tip_ids1:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_flare_tip_ids2:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_flare_tip_ids3:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_flare_tip_ids4:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))

        for line in self.hp_flare_tip_ids1:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_flare_tip_ids2:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_flare_tip_ids3:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_flare_tip_ids4:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))

        for line in self.ap_blower_ids1:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_blower_ids2:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_blower_ids3:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_blower_ids4:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_blower_ids5:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_blower_ids6:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_blower_ids7:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_blower_ids8:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))

        for line in self.hp_blower_ids1:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_blower_ids2:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_blower_ids3:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_blower_ids4:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_blower_ids5:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_blower_ids6:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_blower_ids7:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_blower_ids8:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))

        for line in self.ap_icp_ids1:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_icp_ids2:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_icp_ids3:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_icp_ids4:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_icp_ids5:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))

        for line in self.stand_skid_ids:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))

        for line in self.pilot_misc_ids1:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.pilot_misc_ids2:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.pilot_misc_ids3:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.pilot_misc_ids4:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.pilot_misc_ids5:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.pilot_misc_ids6:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))

        for line in self.hp_pilot_ids1:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_pilot_ids2:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_pilot_ids3:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_pilot_ids4:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_pilot_ids5:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_pilot_ids6:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_pilot_ids7:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.hp_pilot_ids8:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))

        for line in self.ap_pilot_ids1:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_pilot_ids2:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_pilot_ids3:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_pilot_ids4:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_pilot_ids5:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_pilot_ids6:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_pilot_ids7:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.ap_pilot_ids8:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))

        for line in self.pdo_instruments_ids1:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.pdo_instruments_ids2:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.pdo_instruments_ids3:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.pdo_instruments_ids4:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))

        for line in self.guy_wire_package_ids:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))

        for line in self.acwl_ids:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))

        for line in self.ir_monitor_ids:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))

        for line in self.crate_shipping_ids1:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.crate_shipping_ids2:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.crate_shipping_ids3:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.crate_shipping_ids4:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.crate_shipping_ids5:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))

        for line in self.flare_stack_ids1:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.flare_stack_ids2:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))
        for line in self.flare_stack_ids3:
            if line.product:
                data = ({
                    'estimation_id': self.id,
                    'price_unit': line.unit_cost,
                    'product_uom_qty': line.qty,
                    'product_id': line.product.id,
                    'company_id':  self.opportunity_id.company_id.id or self.env.company.id,
                    'product_uom': line.product.product_tmpl_id.uom_id.id,
                    'state': 'draft',
                })
            order_lines.append((0, 0, data))

        if self.org_est_id:
            # estimation_obj = self.env['crm.estimation'].search([('id', '=', self.id)])

            if self.name.split("_",1)[0] == self.name.split("_",1)[0]:
                rev_obj = self.env['earlier.revision.summary'].create({'earlier_revisions_obj': self.id,'earlier_revisions_obj_prev': self.org_est_id.id, 'name': self.org_est_id.estimation_revision,
                     'earlier_revisions': 'Gross Margin'})
                if len(self.order_ids) != 0:
                    for quot in self.order_ids:
                        rev_obj.earlier_revisions_obj_sale = quot.id


        order_obj.order_line = order_lines
        # order_obj.write({
        #     'order_line': order_lines})
        self.quot_ref = order_obj.origin
        self.quot_date = order_obj.date_order

    @api.model
    def create(self, vals):
        vals['date_deadline'] = date.today()
        if not vals.get('org_est_id'):
            # vals['name'] = self.env['ir.sequence'].next_by_code('crm.estimation') or '/'
            opportunity_id = vals.get('opportunity_id')
            comp = self.env['crm.lead'].search([('id', '=', opportunity_id)], limit=1)
            x = int(date.today().strftime("%Y")) % 100
            opportunity_id_name = comp.name
            co = 'EST/' + str(opportunity_id_name)
            n = self.env['ir.sequence'].next_by_code('crm.estimation') or '/'
            vals['name'] = co + '/OPTION' +  n

            vals['estimation_revision'] = 'REV0'
        result = super(Estimation, self).create(vals)

        return result

    def write(self, vals):
        vals['date_deadline'] = date.today()
        result = super(Estimation, self).write(vals)
        return result

    def create_revision(self, default=None):
        default = dict(default or {})
        rev_count = self.search_count([('org_est_id', '=', self.id), ('rev', '=', True)])
        default.update({
            'org_est_id': self.id,
            'name': self.name + "_" + str(rev_count + 1),
            'rev': True,
            'estimation_revision': 'REV' + str(rev_count + 1),
        })
        self.copy(default)
        self.date_deadline = date.today()
        return True


    def add_latest_changes(self):
        for each in self:
            each.flaroman_prdt_id.onchange_line()

    def _get_ap_flare_tip_ttl(self):
        for each in self:
            each.ap_flare_tip_ttl = sum(i.total_cost for i in each.ap_flare_tip_ids1) + sum(i.total_cost for i in each.ap_flare_tip_ids2) + \
                        sum(i.total_cost for i in each.ap_flare_tip_ids3) + sum(i.total_cost for i in each.ap_flare_tip_ids4)

    def _get_hp_flare_tip_ttl(self):
        for each in self:
            each.hp_flare_tip_ttl = sum(i.total_cost for i in each.hp_flare_tip_ids1) + sum(i.total_cost for i in each.hp_flare_tip_ids2) + \
                        sum(i.total_cost for i in each.hp_flare_tip_ids3) + sum(i.total_cost for i in each.hp_flare_tip_ids4)

    def _get_ap_blower_ttl(self):
        for each in self:
            each.ap_blower_ttl = sum(i.total_cost for i in each.ap_blower_ids1) + sum(i.total_cost for i in each.ap_blower_ids2) + \
                        sum(i.total_cost for i in each.ap_blower_ids3) + sum(i.total_cost for i in each.ap_blower_ids4) + \
                        sum(i.total_cost for i in each.ap_blower_ids5) + sum(i.total_cost for i in each.ap_blower_ids6) + \
                        sum(i.total_cost for i in each.ap_blower_ids7) + sum(i.total_cost for i in each.ap_blower_ids8)

    def _get_hp_blower_ttl(self):
        for each in self:
            each.hp_blower_ttl = sum(i.total_cost for i in each.hp_blower_ids1) + sum(i.total_cost for i in each.hp_blower_ids2) + \
                        sum(i.total_cost for i in each.hp_blower_ids3) + sum(i.total_cost for i in each.hp_blower_ids4) + \
                        sum(i.total_cost for i in each.hp_blower_ids5) + sum(i.total_cost for i in each.hp_blower_ids6) + \
                        sum(i.total_cost for i in each.hp_blower_ids7) + sum(i.total_cost for i in each.hp_blower_ids8)

    def _get_ap_icp_ttl(self):
        for each in self:
            each.ap_icp_ttl = sum(i.total_cost for i in each.ap_icp_ids1) + sum(i.total_cost for i in each.ap_icp_ids2) + \
                        sum(i.total_cost for i in each.ap_icp_ids3) + sum(i.total_cost for i in each.ap_icp_ids4) + \
                        sum(i.total_cost for i in each.ap_icp_ids5)

    def _get_stand_skid_ttl(self):
        for each in self:
            each.stand_skid_ttl = sum(i.total_cost for i in each.stand_skid_ids)

    def _get_pilot_misc_ttl(self):
        for each in self:
            each.pilot_misc_ttl = sum(i.total_cost for i in each.pilot_misc_ids1) + sum(i.total_cost for i in each.pilot_misc_ids2) + \
                        sum(i.total_cost for i in each.pilot_misc_ids3) + sum(i.total_cost for i in each.pilot_misc_ids4) + \
                        sum(i.total_cost for i in each.pilot_misc_ids5) + sum(i.total_cost for i in each.pilot_misc_ids6)

    def _get_hp_pilot_ttl(self):
        for each in self:
            each.hp_pilot_ttl = sum(i.total_cost for i in each.hp_pilot_ids1) + sum(i.total_cost for i in each.hp_pilot_ids2) + \
                        sum(i.total_cost for i in each.hp_pilot_ids3) + sum(i.total_cost for i in each.hp_pilot_ids4) + \
                        sum(i.total_cost for i in each.hp_pilot_ids5) + sum(i.total_cost for i in each.hp_pilot_ids6) + \
                        sum(i.total_cost for i in each.hp_pilot_ids7) + sum(i.total_cost for i in each.hp_pilot_ids8)

    def _get_ap_pilot_ttl(self):
        for each in self:
            each.ap_pilot_ttl = sum(i.total_cost for i in each.ap_pilot_ids1) + sum(i.total_cost for i in each.ap_pilot_ids2) + \
                        sum(i.total_cost for i in each.ap_pilot_ids3) + sum(i.total_cost for i in each.ap_pilot_ids4) + \
                        sum(i.total_cost for i in each.ap_pilot_ids5) + sum(i.total_cost for i in each.ap_pilot_ids6) + \
                        sum(i.total_cost for i in each.ap_pilot_ids7) + sum(i.total_cost for i in each.ap_pilot_ids8)

    def _get_pdo_instruments_ttl(self):
        for each in self:
            each.pdo_instruments_ttl = sum(i.total_cost for i in each.pdo_instruments_ids1) + sum(i.total_cost for i in each.pdo_instruments_ids2) + \
                        sum(i.total_cost for i in each.pdo_instruments_ids3) + sum(i.total_cost for i in each.pdo_instruments_ids4)

    def _get_guy_wire_package_ttl(self):
        for each in self:
            each.guy_wire_package_ttl = sum(i.total_cost for i in each.guy_wire_package_ids)

    def _get_acwl_ttl(self):
        for each in self:
            each.acwl_ttl = sum(i.total_cost for i in each.acwl_ids)

    def _get_ir_monitor_ttl(self):
        for each in self:
            each.ir_monitor_ttl = sum(i.total_cost for i in each.ir_monitor_ids)

    def _get_crate_shipping_ttl(self):
        for each in self:
            each.crate_shipping_ttl = sum(i.total_cost for i in each.crate_shipping_ids1) + sum(i.total_cost for i in each.crate_shipping_ids2) + \
                        sum(i.total_cost for i in each.crate_shipping_ids3) + sum(i.total_cost for i in each.crate_shipping_ids4) + \
                        sum(i.total_cost for i in each.crate_shipping_ids5)

    def _get_flare_stack_ttl(self):
        for each in self:
            each.flare_stack_ttl = sum(i.total_cost for i in each.flare_stack_ids1) + sum(i.total_cost for i in each.flare_stack_ids2) + \
                        sum(i.total_cost for i in each.flare_stack_ids3)


    # @api.constrains('ap_qty_1','ap_qty_2','ap_qty_3','hp_qty_1','hp_qty_2','hp_qty_3')
    @api.onchange('ap_qty_1','ap_qty_2','ap_qty_3','hp_qty_1','hp_qty_2','hp_qty_3')
    def onchange_line(self):
        for each in self:
            res = each.flaroman_prdt_id.onchange_quantities()




class EstimationLines(models.Model):
    _name='estimation.product.lines'
    _description = 'Estimate Product Lines'


    estimation_id = fields.Many2one('crm.estimation')
    product = fields.Many2one('flare.product',required=1)
    cost = fields.Float('Cost',compute='_get_cost')
    qty = fields.Float('Quantity',default=1.00,readonly=1)
    markup = fields.Float('Markup',default=1.00,readonly=1)
    retail = fields.Float('Retail',readonly=1,compute="_get_retail")
    item_code = fields.Char('Item Code',related='product.item_code')
    description = fields.Char('Description',related='product.description')

    def _get_retail(self):
        for est in self:
            est.retail = est.markup * est.cost

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    def onchange_quantities(self):
        for each in self:

            for rec in each.estimation_id.ap_flare_tip_ids1:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_flare_tip_ids2:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_flare_tip_ids3:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_flare_tip_ids4:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_flare_tip_ids1:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_flare_tip_ids2:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_flare_tip_ids3:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_flare_tip_ids4:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_blower_ids1:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_blower_ids2:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_blower_ids3:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_blower_ids4:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_blower_ids5:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_blower_ids6:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_blower_ids7:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_blower_ids8:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_blower_ids1:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_blower_ids2:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_blower_ids3:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_blower_ids4:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_blower_ids5:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_blower_ids6:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_blower_ids7:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_blower_ids8:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_icp_ids1:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_icp_ids2:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_icp_ids3:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_icp_ids4:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_icp_ids5:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.stand_skid_ids:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.pilot_misc_ids1:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.pilot_misc_ids2:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.pilot_misc_ids3:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.pilot_misc_ids4:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.pilot_misc_ids5:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.pilot_misc_ids6:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_pilot_ids1:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_pilot_ids2:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_pilot_ids3:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_pilot_ids4:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_pilot_ids5:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_pilot_ids6:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_pilot_ids7:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.hp_pilot_ids8:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_pilot_ids1:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_pilot_ids2:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_pilot_ids3:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_pilot_ids4:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_pilot_ids5:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_pilot_ids6:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_pilot_ids7:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ap_pilot_ids8:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.pdo_instruments_ids1:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.pdo_instruments_ids2:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.pdo_instruments_ids3:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.pdo_instruments_ids4:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.guy_wire_package_ids:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.guy_wire_package_ids:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.acwl_ids:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.ir_monitor_ids:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.crate_shipping_ids1:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.crate_shipping_ids2:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.crate_shipping_ids3:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.crate_shipping_ids4:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.crate_shipping_ids5:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.flare_stack_ids1:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.flare_stack_ids2:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)

            for rec in each.estimation_id.flare_stack_ids3:
                estimation = self.estimation_id
                localdict = {
                    **self._get_base_local_dict(),
                    **{
                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                    }
                }
                localdict.update({
                    'result': None, })
                rec.qty = rec.product.product_tmpl_id._compute_rule(localdict)


    @api.constrains('product')
    # @api.onchange('product')
    def onchange_line(self):
        for each in self:
            if each.estimation_id.copy1 == False:
                if each.product.product_type == 'ap_flare':
                    for rec in each.product.line_ids:
                        order_lines1 = [(5, 0, 0)]
                        order_lines2 = [(5, 0, 0)]
                        order_lines3 = [(5, 0, 0)]
                        order_lines4 = [(5, 0, 0)]
                        for order1 in each.estimation_id.ap_flare_tip_ids1:
                            elist1 = ({
                                'estimation_id': order1.estimation_id.id,
                                'product': order1.product.id,
                                'unit_cost': order1.unit_cost,
                                'qty': order1.qty,
                                'uom_id': order1.uom_id.id,
                                'item_code': order1.item_code,
                            })
                            order_lines1.append((0, 0, elist1))
                        for order2 in each.estimation_id.ap_flare_tip_ids2:
                            elist2 = ({
                                'estimation_id': order2.estimation_id.id,
                                'product': order2.product.id,
                                'unit_cost': order2.unit_cost,
                                'qty': order2.qty,
                                'uom_id': order2.uom_id.id,
                                'item_code': order2.item_code,
                            })
                            order_lines2.append((0, 0, elist2))
                        for order3 in each.estimation_id.ap_flare_tip_ids3:
                            elist3 = ({
                                'estimation_id': order3.estimation_id.id,
                                'product': order3.product.id,
                                'unit_cost': order3.unit_cost,
                                'qty': order3.qty,
                                'uom_id': order3.uom_id.id,
                                'item_code': order3.item_code,
                            })
                            order_lines3.append((0, 0, elist3))
                        for order4 in each.estimation_id.ap_flare_tip_ids4:
                            elist4 = ({
                                'estimation_id': order4.estimation_id.id,
                                'product': order4.product.id,
                                'unit_cost': order4.unit_cost,
                                'qty': order4.qty,
                                'uom_id': order4.uom_id.id,
                                'item_code': order4.item_code,
                            })
                            order_lines4.append((0, 0, elist4))
                        if rec.product_type == 'sub1':

                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines1.append((0, 0, list1))
                            each.estimation_id.ap_flare_tip_ids1 = order_lines1

                        if rec.product_type == 'sub2' and len(each.estimation_id.ap_flare_tip_ids2) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines2.append((0, 0, list1))
                            each.estimation_id.ap_flare_tip_ids2 = order_lines2
                        if rec.product_type == 'sub3' and len(each.estimation_id.ap_flare_tip_ids3) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines3.append((0, 0, list1))
                            each.estimation_id.ap_flare_tip_ids3 = order_lines3
                        if rec.product_type == 'sub4' and len(each.estimation_id.ap_flare_tip_ids4) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines4.append((0, 0, list1))
                            each.estimation_id.ap_flare_tip_ids4 = order_lines4
                if each.product.product_type == 'hp_flare':
                    for rec in each.product.line_ids:
                        order_lines5 = [(5, 0, 0)]
                        order_lines6 = [(5, 0, 0)]
                        order_lines7 = [(5, 0, 0)]
                        order_lines8 = [(5, 0, 0)]
                        for order5 in each.estimation_id.hp_flare_tip_ids1:
                            elist5 = ({
                                'estimation_id': order5.estimation_id.id,
                                'product': order5.product.id,
                                'unit_cost': order5.unit_cost,
                                'qty': order5.qty,
                                'uom_id': order5.uom_id.id,
                                'item_code': order5.item_code,
                            })
                            order_lines5.append((0, 0, elist5))
                        for order6 in each.estimation_id.hp_flare_tip_ids2:
                            elist6 = ({
                                'estimation_id': order6.estimation_id.id,
                                'product': order6.product.id,
                                'unit_cost': order6.unit_cost,
                                'qty': order6.qty,
                                'uom_id': order6.uom_id.id,
                                'item_code': order6.item_code,
                            })
                            order_lines6.append((0, 0, elist6))
                        for order7 in each.estimation_id.hp_flare_tip_ids3:
                            elist7 = ({
                                'estimation_id': order7.estimation_id.id,
                                'product': order7.product.id,
                                'unit_cost': order7.unit_cost,
                                'qty': order7.qty,
                                'uom_id': order7.uom_id.id,
                                'item_code': order7.item_code,
                            })
                            order_lines7.append((0, 0, elist7))
                        for order8 in each.estimation_id.hp_flare_tip_ids4:
                            elist8 = ({
                                'estimation_id': order8.estimation_id.id,
                                'product': order8.product.id,
                                'unit_cost': order8.unit_cost,
                                'qty': order8.qty,
                                'uom_id': order8.uom_id.id,
                                'item_code': order8.item_code,
                            })
                            order_lines8.append((0, 0, elist8))

                        if rec.product_type == 'sub1' and len(each.estimation_id.hp_flare_tip_ids1) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines5.append((0, 0, list1))
                            each.estimation_id.hp_flare_tip_ids1 = order_lines5
                        if rec.product_type == 'sub2' and len(each.estimation_id.hp_flare_tip_ids2) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines6.append((0, 0, list1))
                            each.estimation_id.hp_flare_tip_ids2 = order_lines6
                        if rec.product_type == 'sub3' and len(each.estimation_id.hp_flare_tip_ids3) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines7.append((0, 0, list1))
                            each.estimation_id.hp_flare_tip_ids3 = order_lines7
                        if rec.product_type == 'sub4' and len(each.estimation_id.hp_flare_tip_ids4) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines8.append((0, 0, list1))
                            each.estimation_id.hp_flare_tip_ids4 = order_lines8
                if each.product.product_type == 'ap_blower':
                    for rec in each.product.line_ids:
                        order_lines1 = [(5, 0, 0)]
                        order_lines2 = [(5, 0, 0)]
                        order_lines3 = [(5, 0, 0)]
                        order_lines4 = [(5, 0, 0)]
                        order_lines5 = [(5, 0, 0)]
                        order_lines6 = [(5, 0, 0)]
                        order_lines7 = [(5, 0, 0)]
                        order_lines8 = [(5, 0, 0)]
                        for order1 in each.estimation_id.ap_blower_ids1:
                            elist1 = ({
                                'estimation_id': order1.estimation_id.id,
                                'product': order1.product.id,
                                'unit_cost': order1.unit_cost,
                                'qty': order1.qty,
                                'uom_id': order1.uom_id.id,
                                'item_code': order1.item_code,
                            })
                            order_lines1.append((0, 0, elist1))
                        for order2 in each.estimation_id.ap_blower_ids2:
                            elist2 = ({
                                'estimation_id': order2.estimation_id.id,
                                'product': order2.product.id,
                                'unit_cost': order2.unit_cost,
                                'qty': order2.qty,
                                'uom_id': order2.uom_id.id,
                                'item_code': order2.item_code,
                            })
                            order_lines2.append((0, 0, elist2))
                        for order3 in each.estimation_id.ap_blower_ids3:
                            elist3 = ({
                                'estimation_id': order3.estimation_id.id,
                                'product': order3.product.id,
                                'unit_cost': order3.unit_cost,
                                'qty': order3.qty,
                                'uom_id': order3.uom_id.id,
                                'item_code': order3.item_code,
                            })
                            order_lines3.append((0, 0, elist3))
                        for order4 in each.estimation_id.ap_blower_ids4:
                            elist4 = ({
                                'estimation_id': order4.estimation_id.id,
                                'product': order4.product.id,
                                'unit_cost': order4.unit_cost,
                                'qty': order4.qty,
                                'uom_id': order4.uom_id.id,
                                'item_code': order4.item_code,
                            })
                            order_lines4.append((0, 0, elist4))
                        for order5 in each.estimation_id.ap_blower_ids5:
                            elist5 = ({
                                'estimation_id': order5.estimation_id.id,
                                'product': order5.product.id,
                                'unit_cost': order5.unit_cost,
                                'qty': order5.qty,
                                'uom_id': order5.uom_id.id,
                                'item_code': order5.item_code,
                            })
                            order_lines5.append((0, 0, elist5))
                        for order6 in each.estimation_id.ap_blower_ids6:
                            elist6 = ({
                                'estimation_id': order6.estimation_id.id,
                                'product': order6.product.id,
                                'unit_cost': order6.unit_cost,
                                'qty': order6.qty,
                                'uom_id': order6.uom_id.id,
                                'item_code': order6.item_code,
                            })
                            order_lines6.append((0, 0, elist6))
                        for order7 in each.estimation_id.ap_blower_ids7:
                            elist7 = ({
                                'estimation_id': order7.estimation_id.id,
                                'product': order7.product.id,
                                'unit_cost': order7.unit_cost,
                                'qty': order7.qty,
                                'uom_id': order7.uom_id.id,
                                'item_code': order7.item_code,
                            })
                            order_lines7.append((0, 0, elist7))
                        for order8 in each.estimation_id.ap_blower_ids8:
                            elist8 = ({
                                'estimation_id': order8.estimation_id.id,
                                'product': order8.product.id,
                                'unit_cost': order8.unit_cost,
                                'qty': order8.qty,
                                'uom_id': order8.uom_id.id,
                                'item_code': order8.item_code,
                            })
                            order_lines8.append((0, 0, elist8))

                        if rec.product_type == 'sub5' and len(each.estimation_id.ap_blower_ids1) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines1.append((0, 0, list1))
                            each.estimation_id.ap_blower_ids1 = order_lines1
                        if rec.product_type == 'sub6' and len(each.estimation_id.ap_blower_ids2) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines2.append((0, 0, list1))
                            each.estimation_id.ap_blower_ids2 = order_lines2
                        if rec.product_type == 'sub7' and len(each.estimation_id.ap_blower_ids3) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines3.append((0, 0, list1))
                            each.estimation_id.ap_blower_ids3 = order_lines3
                        if rec.product_type == 'sub8' and len(each.estimation_id.ap_blower_ids4) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines4.append((0, 0, list1))
                            each.estimation_id.ap_blower_ids4 = order_lines4
                        if rec.product_type == 'sub9' and len(each.estimation_id.ap_blower_ids5) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines5.append((0, 0, list1))
                            each.estimation_id.ap_blower_ids5 = order_lines5
                        if rec.product_type == 'sub10' and len(each.estimation_id.ap_blower_ids6) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines6.append((0, 0, list1))
                            each.estimation_id.ap_blower_ids6 = order_lines6
                        if rec.product_type == 'sub11' and len(each.estimation_id.ap_blower_ids7) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines7.append((0, 0, list1))
                            each.estimation_id.ap_blower_ids7 = order_lines7
                        if rec.product_type == 'sub12' and len(each.estimation_id.ap_blower_ids8) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines8.append((0, 0, list1))
                            each.estimation_id.ap_blower_ids8 = order_lines8

                if each.product.product_type == 'hp_blower':
                    for rec in each.product.line_ids:
                        order_lines1 = [(5, 0, 0)]
                        order_lines2 = [(5, 0, 0)]
                        order_lines3 = [(5, 0, 0)]
                        order_lines4 = [(5, 0, 0)]
                        order_lines5 = [(5, 0, 0)]
                        order_lines6 = [(5, 0, 0)]
                        order_lines7 = [(5, 0, 0)]
                        order_lines8 = [(5, 0, 0)]
                        for order1 in each.estimation_id.hp_blower_ids1:
                            elist1 = ({
                                'estimation_id': order1.estimation_id.id,
                                'product': order1.product.id,
                                'unit_cost': order1.unit_cost,
                                'qty': order1.qty,
                                'uom_id': order1.uom_id.id,
                                'item_code': order1.item_code,
                            })
                            order_lines1.append((0, 0, elist1))
                        for order2 in each.estimation_id.hp_blower_ids2:
                            elist2 = ({
                                'estimation_id': order2.estimation_id.id,
                                'product': order2.product.id,
                                'unit_cost': order2.unit_cost,
                                'qty': order2.qty,
                                'uom_id': order2.uom_id.id,
                                'item_code': order2.item_code,
                            })
                            order_lines2.append((0, 0, elist2))
                        for order3 in each.estimation_id.hp_blower_ids3:
                            elist3 = ({
                                'estimation_id': order3.estimation_id.id,
                                'product': order3.product.id,
                                'unit_cost': order3.unit_cost,
                                'qty': order3.qty,
                                'uom_id': order3.uom_id.id,
                                'item_code': order3.item_code,
                            })
                            order_lines3.append((0, 0, elist3))
                        for order4 in each.estimation_id.hp_blower_ids4:
                            elist4 = ({
                                'estimation_id': order4.estimation_id.id,
                                'product': order4.product.id,
                                'unit_cost': order4.unit_cost,
                                'qty': order4.qty,
                                'uom_id': order4.uom_id.id,
                                'item_code': order4.item_code,
                            })
                            order_lines4.append((0, 0, elist4))
                        for order5 in each.estimation_id.hp_blower_ids5:
                            elist5 = ({
                                'estimation_id': order5.estimation_id.id,
                                'product': order5.product.id,
                                'unit_cost': order5.unit_cost,
                                'qty': order5.qty,
                                'uom_id': order5.uom_id.id,
                                'item_code': order5.item_code,
                            })
                            order_lines5.append((0, 0, elist5))
                        for order6 in each.estimation_id.hp_blower_ids6:
                            elist6 = ({
                                'estimation_id': order6.estimation_id.id,
                                'product': order6.product.id,
                                'unit_cost': order6.unit_cost,
                                'qty': order6.qty,
                                'uom_id': order6.uom_id.id,
                                'item_code': order6.item_code,
                            })
                            order_lines6.append((0, 0, elist6))
                        for order7 in each.estimation_id.hp_blower_ids7:
                            elist7 = ({
                                'estimation_id': order7.estimation_id.id,
                                'product': order7.product.id,
                                'unit_cost': order7.unit_cost,
                                'qty': order7.qty,
                                'uom_id': order7.uom_id.id,
                                'item_code': order7.item_code,
                            })
                            order_lines7.append((0, 0, elist7))
                        for order8 in each.estimation_id.hp_blower_ids8:
                            elist8 = ({
                                'estimation_id': order8.estimation_id.id,
                                'product': order8.product.id,
                                'unit_cost': order8.unit_cost,
                                'qty': order8.qty,
                                'uom_id': order8.uom_id.id,
                                'item_code': order8.item_code,
                            })
                            order_lines8.append((0, 0, elist8))


                        if rec.product_type == 'sub5' and len(each.estimation_id.hp_blower_ids1) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines1.append((0, 0, list1))
                            each.estimation_id.hp_blower_ids1 = order_lines1
                        if rec.product_type == 'sub6' and len(each.estimation_id.hp_blower_ids2) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines2.append((0, 0, list1))
                            each.estimation_id.hp_blower_ids2 = order_lines2
                        if rec.product_type == 'sub7' and len(each.estimation_id.hp_blower_ids3) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines3.append((0, 0, list1))
                            each.estimation_id.hp_blower_ids3 = order_lines3
                        if rec.product_type == 'sub8' and len(each.estimation_id.hp_blower_ids4) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines4.append((0, 0, list1))
                            each.estimation_id.hp_blower_ids4 = order_lines4
                        if rec.product_type == 'sub9' and len(each.estimation_id.hp_blower_ids5) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines5.append((0, 0, list1))
                            each.estimation_id.hp_blower_ids5 = order_lines5
                        if rec.product_type == 'sub10' and len(each.estimation_id.hp_blower_ids6) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines6.append((0, 0, list1))
                            each.estimation_id.hp_blower_ids6 = order_lines6
                        if rec.product_type == 'sub11' and len(each.estimation_id.hp_blower_ids7) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines7.append((0, 0, list1))
                            each.estimation_id.hp_blower_ids7 = order_lines7
                        if rec.product_type == 'sub12' and len(each.estimation_id.hp_blower_ids8) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines8.append((0, 0, list1))
                            each.estimation_id.hp_blower_ids8 = order_lines8
                if each.product.product_type == 'ap_icp':
                    for rec in each.product.line_ids:
                        order_lines1 = [(5, 0, 0)]
                        order_lines2 = [(5, 0, 0)]
                        order_lines3 = [(5, 0, 0)]
                        order_lines4 = [(5, 0, 0)]
                        order_lines5 = [(5, 0, 0)]
                        for order1 in each.estimation_id.ap_icp_ids1:
                            elist1 = ({
                                'estimation_id': order1.estimation_id.id,
                                'product': order1.product.id,
                                'unit_cost': order1.unit_cost,
                                'qty': order1.qty,
                                'uom_id': order1.uom_id.id,
                                'item_code': order1.item_code,
                            })
                            order_lines1.append((0, 0, elist1))
                        for order2 in each.estimation_id.ap_icp_ids2:
                            elist2 = ({
                                'estimation_id': order2.estimation_id.id,
                                'product': order2.product.id,
                                'unit_cost': order2.unit_cost,
                                'qty': order2.qty,
                                'uom_id': order2.uom_id.id,
                                'item_code': order2.item_code,
                            })
                            order_lines2.append((0, 0, elist2))
                        for order3 in each.estimation_id.ap_icp_ids3:
                            elist3 = ({
                                'estimation_id': order3.estimation_id.id,
                                'product': order3.product.id,
                                'unit_cost': order3.unit_cost,
                                'qty': order3.qty,
                                'uom_id': order3.uom_id.id,
                                'item_code': order3.item_code,
                            })
                            order_lines3.append((0, 0, elist3))
                        for order4 in each.estimation_id.ap_icp_ids4:
                            elist4 = ({
                                'estimation_id': order4.estimation_id.id,
                                'product': order4.product.id,
                                'unit_cost': order4.unit_cost,
                                'qty': order4.qty,
                                'uom_id': order4.uom_id.id,
                                'item_code': order4.item_code,
                            })
                            order_lines4.append((0, 0, elist4))
                        for order5 in each.estimation_id.ap_icp_ids5:
                            elist5 = ({
                                'estimation_id': order5.estimation_id.id,
                                'product': order5.product.id,
                                'unit_cost': order5.unit_cost,
                                'qty': order5.qty,
                                'uom_id': order5.uom_id.id,
                                'item_code': order5.item_code,
                            })
                            order_lines5.append((0, 0, elist5))

                        if rec.product_type == 'sub13' and len(each.estimation_id.ap_icp_ids1) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines1.append((0, 0, list1))
                            each.estimation_id.ap_icp_ids1 = order_lines1
                        if rec.product_type == 'sub14' and len(each.estimation_id.ap_icp_ids2) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines2.append((0, 0, list1))
                            each.estimation_id.ap_icp_ids2 = order_lines2
                        if rec.product_type == 'sub15' and len(each.estimation_id.ap_icp_ids3) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines3.append((0, 0, list1))
                            each.estimation_id.ap_icp_ids3 = order_lines3
                        if rec.product_type == 'sub16' and len(each.estimation_id.ap_icp_ids4) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines4.append((0, 0, list1))
                            each.estimation_id.ap_icp_ids4 = order_lines4
                        if rec.product_type == 'sub4' and len(each.estimation_id.ap_icp_ids5) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines5.append((0, 0, list1))
                            each.estimation_id.ap_icp_ids5 = order_lines5
                if each.product.product_type == 'stands':
                    for rec in each.product.line_ids:
                        order_lines1 = [(5, 0, 0)]
                        for order1 in each.estimation_id.stand_skid_ids:
                            elist1 = ({
                                'estimation_id': order1.estimation_id.id,
                                'product': order1.product.id,
                                'unit_cost': order1.unit_cost,
                                'qty': order1.qty,
                                'uom_id': order1.uom_id.id,
                                'item_code': order1.item_code,
                            })
                            order_lines1.append((0, 0, elist1))

                        if rec.product_type == 'sub17' and len(each.estimation_id.stand_skid_ids) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines1.append((0, 0, list1))
                            each.estimation_id.stand_skid_ids = order_lines1

                if each.product.product_type == 'pilot':
                    for rec in each.product.line_ids:
                        order_lines1 = [(5, 0, 0)]
                        order_lines2 = [(5, 0, 0)]
                        order_lines3 = [(5, 0, 0)]
                        order_lines4 = [(5, 0, 0)]
                        order_lines5 = [(5, 0, 0)]
                        order_lines6 = [(5, 0, 0)]
                        for order1 in each.estimation_id.pilot_misc_ids1:
                            elist1 = ({
                                'estimation_id': order1.estimation_id.id,
                                'product': order1.product.id,
                                'unit_cost': order1.unit_cost,
                                'qty': order1.qty,
                                'uom_id': order1.uom_id.id,
                                'item_code': order1.item_code,
                            })
                            order_lines1.append((0, 0, elist1))
                        for order2 in each.estimation_id.pilot_misc_ids2:
                            elist2 = ({
                                'estimation_id': order2.estimation_id.id,
                                'product': order2.product.id,
                                'unit_cost': order2.unit_cost,
                                'qty': order2.qty,
                                'uom_id': order2.uom_id.id,
                                'item_code': order2.item_code,
                            })
                            order_lines2.append((0, 0, elist2))
                        for order3 in each.estimation_id.pilot_misc_ids3:
                            elist3 = ({
                                'estimation_id': order3.estimation_id.id,
                                'product': order3.product.id,
                                'unit_cost': order3.unit_cost,
                                'qty': order3.qty,
                                'uom_id': order3.uom_id.id,
                                'item_code': order3.item_code,
                            })
                            order_lines3.append((0, 0, elist3))
                        for order4 in each.estimation_id.pilot_misc_ids4:
                            elist4 = ({
                                'estimation_id': order4.estimation_id.id,
                                'product': order4.product.id,
                                'unit_cost': order4.unit_cost,
                                'qty': order4.qty,
                                'uom_id': order4.uom_id.id,
                                'item_code': order4.item_code,
                            })
                            order_lines4.append((0, 0, elist4))
                        for order5 in each.estimation_id.pilot_misc_ids5:
                            elist5 = ({
                                'estimation_id': order5.estimation_id.id,
                                'product': order5.product.id,
                                'unit_cost': order5.unit_cost,
                                'qty': order5.qty,
                                'uom_id': order5.uom_id.id,
                                'item_code': order5.item_code,
                            })
                            order_lines5.append((0, 0, elist5))
                        for order6 in each.estimation_id.pilot_misc_ids6:
                            elist6 = ({
                                'estimation_id': order6.estimation_id.id,
                                'product': order6.product.id,
                                'unit_cost': order6.unit_cost,
                                'qty': order6.qty,
                                'uom_id': order6.uom_id.id,
                                'item_code': order6.item_code,
                            })
                            order_lines6.append((0, 0, elist6))

                        if rec.product_type == 'sub18' and len(each.estimation_id.pilot_misc_ids1) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines1.append((0, 0, list1))
                            each.estimation_id.pilot_misc_ids1 = order_lines1
                        if rec.product_type == 'sub19' and len(each.estimation_id.pilot_misc_ids2) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines2.append((0, 0, list1))
                            each.estimation_id.pilot_misc_ids2 = order_lines2
                        if rec.product_type == 'sub20' and len(each.estimation_id.pilot_misc_ids3) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines3.append((0, 0, list1))
                            each.estimation_id.pilot_misc_ids3 = order_lines3
                        if rec.product_type == 'sub21' and len(each.estimation_id.pilot_misc_ids4) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines4.append((0, 0, list1))
                            each.estimation_id.pilot_misc_ids4 = order_lines4
                        if rec.product_type == 'sub22' and len(each.estimation_id.pilot_misc_ids5) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines5.append((0, 0, list1))
                            each.estimation_id.pilot_misc_ids5 = order_lines5
                        if rec.product_type == 'sub12' and len(each.estimation_id.pilot_misc_ids6) == 0:
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines6.append((0, 0, list1))
                            each.estimation_id.pilot_misc_ids6 = order_lines6

                if each.product.product_type == 'hp_pilots':
                    for rec in each.product.line_ids:
                        order_lines1 = [(5, 0, 0)]
                        order_lines2 = [(5, 0, 0)]
                        order_lines3 = [(5, 0, 0)]
                        order_lines4 = [(5, 0, 0)]
                        order_lines5 = [(5, 0, 0)]
                        order_lines6 = [(5, 0, 0)]
                        order_lines7 = [(5, 0, 0)]
                        order_lines8 = [(5, 0, 0)]
                        for order1 in each.estimation_id.hp_pilot_ids1:
                            elist1 = ({
                                'estimation_id': order1.estimation_id.id,
                                'product': order1.product.id,
                                'unit_cost': order1.unit_cost,
                                'qty': order1.qty,
                                'uom_id': order1.uom_id.id,
                                'item_code': order1.item_code,
                            })
                            order_lines1.append((0, 0, elist1))
                        for order2 in each.estimation_id.hp_pilot_ids2:
                            elist2 = ({
                                'estimation_id': order2.estimation_id.id,
                                'product': order2.product.id,
                                'unit_cost': order2.unit_cost,
                                'qty': order2.qty,
                                'uom_id': order2.uom_id.id,
                                'item_code': order2.item_code,
                            })
                            order_lines2.append((0, 0, elist2))
                        for order3 in each.estimation_id.hp_pilot_ids3:
                            elist3 = ({
                                'estimation_id': order3.estimation_id.id,
                                'product': order3.product.id,
                                'unit_cost': order3.unit_cost,
                                'qty': order3.qty,
                                'uom_id': order3.uom_id.id,
                                'item_code': order3.item_code,
                            })
                            order_lines3.append((0, 0, elist3))
                        for order4 in each.estimation_id.hp_pilot_ids4:
                            elist4 = ({
                                'estimation_id': order4.estimation_id.id,
                                'product': order4.product.id,
                                'unit_cost': order4.unit_cost,
                                'qty': order4.qty,
                                'uom_id': order4.uom_id.id,
                                'item_code': order4.item_code,
                            })
                            order_lines4.append((0, 0, elist4))
                        for order5 in each.estimation_id.hp_pilot_ids5:
                            elist5 = ({
                                'estimation_id': order5.estimation_id.id,
                                'product': order5.product.id,
                                'unit_cost': order5.unit_cost,
                                'qty': order5.qty,
                                'uom_id': order5.uom_id.id,
                                'item_code': order5.item_code,
                            })
                            order_lines5.append((0, 0, elist5))
                        for order6 in each.estimation_id.hp_pilot_ids6:
                            elist6 = ({
                                'estimation_id': order6.estimation_id.id,
                                'product': order6.product.id,
                                'unit_cost': order6.unit_cost,
                                'qty': order6.qty,
                                'uom_id': order6.uom_id.id,
                                'item_code': order6.item_code,
                            })
                            order_lines6.append((0, 0, elist6))
                        for order7 in each.estimation_id.hp_pilot_ids7:
                            elist7 = ({
                                'estimation_id': order7.estimation_id.id,
                                'product': order7.product.id,
                                'unit_cost': order7.unit_cost,
                                'qty': order7.qty,
                                'uom_id': order7.uom_id.id,
                                'item_code': order7.item_code,
                            })
                            order_lines7.append((0, 0, elist7))
                        for order8 in each.estimation_id.hp_pilot_ids8:
                            elist8 = ({
                                'estimation_id': order8.estimation_id.id,
                                'product': order8.product.id,
                                'unit_cost': order8.unit_cost,
                                'qty': order8.qty,
                                'uom_id': order8.uom_id.id,
                                'item_code': order8.item_code,
                            })
                            order_lines8.append((0, 0, elist8))

                        if rec.product_type == 'sub23' and len(each.estimation_id.hp_pilot_ids1) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines1.append((0, 0, list1))
                            each.estimation_id.hp_pilot_ids1 = order_lines1
                        if rec.product_type == 'sub24' and len(each.estimation_id.hp_pilot_ids2) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines2.append((0, 0, list1))
                            each.estimation_id.hp_pilot_ids2 = order_lines2
                        if rec.product_type == 'sub25' and len(each.estimation_id.hp_pilot_ids3) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines3.append((0, 0, list1))
                            each.estimation_id.hp_pilot_ids3 = order_lines3
                        if rec.product_type == 'sub26' and len(each.estimation_id.hp_pilot_ids4) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines4.append((0, 0, list1))
                            each.estimation_id.hp_pilot_ids4 = order_lines4
                        if rec.product_type == 'sub27' and len(each.estimation_id.hp_pilot_ids5) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines5.append((0, 0, list1))
                            each.estimation_id.hp_pilot_ids5 = order_lines5
                        if rec.product_type == 'sub28' and len(each.estimation_id.hp_pilot_ids6) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines6.append((0, 0, list1))
                            each.estimation_id.hp_pilot_ids6 = order_lines6
                        if rec.product_type == 'sub29' and len(each.estimation_id.hp_pilot_ids7) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines7.append((0, 0, list1))
                            each.estimation_id.hp_pilot_ids7 = order_lines7
                        if rec.product_type == 'sub30' and len(each.estimation_id.hp_pilot_ids8) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines8.append((0, 0, list1))
                            each.estimation_id.hp_pilot_ids8 = order_lines8
                if each.product.product_type == 'ap_pilots':
                    for rec in each.product.line_ids:
                        order_lines1 = [(5, 0, 0)]
                        order_lines2 = [(5, 0, 0)]
                        order_lines3 = [(5, 0, 0)]
                        order_lines4 = [(5, 0, 0)]
                        order_lines5 = [(5, 0, 0)]
                        order_lines6 = [(5, 0, 0)]
                        order_lines7 = [(5, 0, 0)]
                        order_lines8 = [(5, 0, 0)]
                        for order1 in each.estimation_id.ap_pilot_ids1:
                            elist1 = ({
                                'estimation_id': order1.estimation_id.id,
                                'product': order1.product.id,
                                'unit_cost': order1.unit_cost,
                                'qty': order1.qty,
                                'uom_id': order1.uom_id.id,
                                'item_code': order1.item_code,
                            })
                            order_lines1.append((0, 0, elist1))
                        for order2 in each.estimation_id.ap_pilot_ids2:
                            elist2 = ({
                                'estimation_id': order2.estimation_id.id,
                                'product': order2.product.id,
                                'unit_cost': order2.unit_cost,
                                'qty': order2.qty,
                                'uom_id': order2.uom_id.id,
                                'item_code': order2.item_code,
                            })
                            order_lines2.append((0, 0, elist2))
                        for order3 in each.estimation_id.ap_pilot_ids3:
                            elist3 = ({
                                'estimation_id': order3.estimation_id.id,
                                'product': order3.product.id,
                                'unit_cost': order3.unit_cost,
                                'qty': order3.qty,
                                'uom_id': order3.uom_id.id,
                                'item_code': order3.item_code,
                            })
                            order_lines3.append((0, 0, elist3))
                        for order4 in each.estimation_id.ap_pilot_ids4:
                            elist4 = ({
                                'estimation_id': order4.estimation_id.id,
                                'product': order4.product.id,
                                'unit_cost': order4.unit_cost,
                                'qty': order4.qty,
                                'uom_id': order4.uom_id.id,
                                'item_code': order4.item_code,
                            })
                            order_lines4.append((0, 0, elist4))
                        for order5 in each.estimation_id.ap_pilot_ids5:
                            elist5 = ({
                                'estimation_id': order5.estimation_id.id,
                                'product': order5.product.id,
                                'unit_cost': order5.unit_cost,
                                'qty': order5.qty,
                                'uom_id': order5.uom_id.id,
                                'item_code': order5.item_code,
                            })
                            order_lines5.append((0, 0, elist5))
                        for order6 in each.estimation_id.ap_pilot_ids6:
                            elist6 = ({
                                'estimation_id': order6.estimation_id.id,
                                'product': order6.product.id,
                                'unit_cost': order6.unit_cost,
                                'qty': order6.qty,
                                'uom_id': order6.uom_id.id,
                                'item_code': order6.item_code,
                            })
                            order_lines6.append((0, 0, elist6))
                        for order7 in each.estimation_id.ap_pilot_ids7:
                            elist7 = ({
                                'estimation_id': order7.estimation_id.id,
                                'product': order7.product.id,
                                'unit_cost': order7.unit_cost,
                                'qty': order7.qty,
                                'uom_id': order7.uom_id.id,
                                'item_code': order7.item_code,
                            })
                            order_lines7.append((0, 0, elist7))
                        for order8 in each.estimation_id.ap_pilot_ids8:
                            elist8 = ({
                                'estimation_id': order8.estimation_id.id,
                                'product': order8.product.id,
                                'unit_cost': order8.unit_cost,
                                'qty': order8.qty,
                                'uom_id': order8.uom_id.id,
                                'item_code': order8.item_code,
                            })
                            order_lines8.append((0, 0, elist8))


                        if rec.product_type == 'sub23' and len(each.estimation_id.ap_pilot_ids1) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines1.append((0, 0, list1))
                            each.estimation_id.ap_pilot_ids1 = order_lines1
                        if rec.product_type == 'sub24' and len(each.estimation_id.ap_pilot_ids2) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines2.append((0, 0, list1))
                            each.estimation_id.ap_pilot_ids2 = order_lines2
                        if rec.product_type == 'sub25' and len(each.estimation_id.ap_pilot_ids3) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines3.append((0, 0, list1))
                            each.estimation_id.ap_pilot_ids3 = order_lines3
                        if rec.product_type == 'sub26' and len(each.estimation_id.ap_pilot_ids4) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines4.append((0, 0, list1))
                            each.estimation_id.ap_pilot_ids4 = order_lines4
                        if rec.product_type == 'sub27' and len(each.estimation_id.ap_pilot_ids5) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines5.append((0, 0, list1))
                            each.estimation_id.ap_pilot_ids5 = order_lines5
                        if rec.product_type == 'sub28' and len(each.estimation_id.ap_pilot_ids6) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines6.append((0, 0, list1))
                            each.estimation_id.ap_pilot_ids6 = order_lines6
                        if rec.product_type == 'sub29' and len(each.estimation_id.ap_pilot_ids7) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines7.append((0, 0, list1))
                            each.estimation_id.ap_pilot_ids7 = order_lines7
                        if rec.product_type == 'sub30' and len(each.estimation_id.ap_pilot_ids8) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines8.append((0, 0, list1))
                            each.estimation_id.ap_pilot_ids8 = order_lines8
                if each.product.product_type == 'pdo':
                    for rec in each.product.line_ids:
                        order_lines1 = [(5, 0, 0)]
                        order_lines2 = [(5, 0, 0)]
                        order_lines3 = [(5, 0, 0)]
                        order_lines4 = [(5, 0, 0)]
                        for order1 in each.estimation_id.pdo_instruments_ids1:
                            elist1 = ({
                                'estimation_id': order1.estimation_id.id,
                                'product': order1.product.id,
                                'unit_cost': order1.unit_cost,
                                'qty': order1.qty,
                                'uom_id': order1.uom_id.id,
                                'item_code': order1.item_code,
                            })
                            order_lines1.append((0, 0, elist1))
                        for order2 in each.estimation_id.pdo_instruments_ids2:
                            elist2 = ({
                                'estimation_id': order2.estimation_id.id,
                                'product': order2.product.id,
                                'unit_cost': order2.unit_cost,
                                'qty': order2.qty,
                                'uom_id': order2.uom_id.id,
                                'item_code': order2.item_code,
                            })
                            order_lines2.append((0, 0, elist2))
                        for order3 in each.estimation_id.pdo_instruments_ids3:
                            elist3 = ({
                                'estimation_id': order3.estimation_id.id,
                                'product': order3.product.id,
                                'unit_cost': order3.unit_cost,
                                'qty': order3.qty,
                                'uom_id': order3.uom_id.id,
                                'item_code': order3.item_code,
                            })
                            order_lines3.append((0, 0, elist3))
                        for order4 in each.estimation_id.pdo_instruments_ids4:
                            elist4 = ({
                                'estimation_id': order4.estimation_id.id,
                                'product': order4.product.id,
                                'unit_cost': order4.unit_cost,
                                'qty': order4.qty,
                                'uom_id': order4.uom_id.id,
                                'item_code': order4.item_code,
                            })
                            order_lines4.append((0, 0, elist4))

                        if rec.product_type == 'sub31' and len(each.estimation_id.pdo_instruments_ids1) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines1.append((0, 0, list1))
                            each.estimation_id.pdo_instruments_ids1 = order_lines1
                        if rec.product_type == 'sub32' and len(each.estimation_id.pdo_instruments_ids2) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines2.append((0, 0, list1))
                            each.estimation_id.pdo_instruments_ids2 = order_lines2
                        if rec.product_type == 'sub33' and len(each.estimation_id.pdo_instruments_ids3) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines3.append((0, 0, list1))
                            each.estimation_id.pdo_instruments_ids3 = order_lines3
                        if rec.product_type == 'sub34' and len(each.estimation_id.pdo_instruments_ids4) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines4.append((0, 0, list1))
                            each.estimation_id.pdo_instruments_ids4 = order_lines4
                if each.product.product_type == 'guy':
                    for rec in each.product.line_ids:
                        order_lines1 = [(5, 0, 0)]
                        for order1 in each.estimation_id.guy_wire_package_ids:
                            elist1 = ({
                                'estimation_id': order1.estimation_id.id,
                                'product': order1.product.id,
                                'unit_cost': order1.unit_cost,
                                'qty': order1.qty,
                                'uom_id': order1.uom_id.id,
                                'item_code': order1.item_code,
                            })
                            order_lines1.append((0, 0, elist1))

                        if rec.product_type == 'sub35' and len(each.estimation_id.guy_wire_package_ids) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines1.append((0, 0, list1))
                            each.estimation_id.guy_wire_package_ids = order_lines1
                if each.product.product_type == 'acwl':
                    for rec in each.product.line_ids:
                        order_lines1 = [(5, 0, 0)]
                        for order1 in each.estimation_id.acwl_ids:
                            elist1 = ({
                                'estimation_id': order1.estimation_id.id,
                                'product': order1.product.id,
                                'unit_cost': order1.unit_cost,
                                'qty': order1.qty,
                                'uom_id': order1.uom_id.id,
                                'item_code': order1.item_code,
                            })
                            order_lines1.append((0, 0, elist1))

                        if rec.product_type == 'sub36' and len(each.estimation_id.acwl_ids) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines1.append((0, 0, list1))
                            each.estimation_id.acwl_ids = order_lines1
                if each.product.product_type == 'ir_monitor':
                    for rec in each.product.line_ids:
                        order_lines1 = [(5, 0, 0)]
                        for order1 in each.estimation_id.ir_monitor_ids:
                            elist1 = ({
                                'estimation_id': order1.estimation_id.id,
                                'product': order1.product.id,
                                'unit_cost': order1.unit_cost,
                                'qty': order1.qty,
                                'uom_id': order1.uom_id.id,
                                'item_code': order1.item_code,
                            })
                            order_lines1.append((0, 0, elist1))

                        if rec.product_type == 'sub37' and len(each.estimation_id.ir_monitor_ids) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines1.append((0, 0, list1))
                            each.estimation_id.ir_monitor_ids = order_lines1
                if each.product.product_type == 'crate':
                    for rec in each.product.line_ids:
                        order_lines1 = [(5, 0, 0)]
                        order_lines2 = [(5, 0, 0)]
                        order_lines3 = [(5, 0, 0)]
                        order_lines4 = [(5, 0, 0)]
                        order_lines5 = [(5, 0, 0)]
                        for order1 in each.estimation_id.crate_shipping_ids1:
                            elist1 = ({
                                'estimation_id': order1.estimation_id.id,
                                'product': order1.product.id,
                                'unit_cost': order1.unit_cost,
                                'qty': order1.qty,
                                'uom_id': order1.uom_id.id,
                                'item_code': order1.item_code,
                            })
                            order_lines1.append((0, 0, elist1))
                        for order2 in each.estimation_id.crate_shipping_ids2:
                            elist2 = ({
                                'estimation_id': order2.estimation_id.id,
                                'product': order2.product.id,
                                'unit_cost': order2.unit_cost,
                                'qty': order2.qty,
                                'uom_id': order2.uom_id.id,
                                'item_code': order2.item_code,
                            })
                            order_lines2.append((0, 0, elist2))
                        for order3 in each.estimation_id.crate_shipping_ids3:
                            elist3 = ({
                                'estimation_id': order3.estimation_id.id,
                                'product': order3.product.id,
                                'unit_cost': order3.unit_cost,
                                'qty': order3.qty,
                                'uom_id': order3.uom_id.id,
                                'item_code': order3.item_code,
                            })
                            order_lines3.append((0, 0, elist3))
                        for order4 in each.estimation_id.crate_shipping_ids4:
                            elist4 = ({
                                'estimation_id': order4.estimation_id.id,
                                'product': order4.product.id,
                                'unit_cost': order4.unit_cost,
                                'qty': order4.qty,
                                'uom_id': order4.uom_id.id,
                                'item_code': order4.item_code,
                            })
                            order_lines4.append((0, 0, elist4))
                        for order5 in each.estimation_id.crate_shipping_ids5:
                            elist5 = ({
                                'estimation_id': order5.estimation_id.id,
                                'product': order5.product.id,
                                'unit_cost': order5.unit_cost,
                                'qty': order5.qty,
                                'uom_id': order5.uom_id.id,
                                'item_code': order5.item_code,
                            })
                            order_lines5.append((0, 0, elist5))


                        if rec.product_type == 'sub38' and len(each.estimation_id.crate_shipping_ids1) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines1.append((0, 0, list1))
                            each.estimation_id.crate_shipping_ids1 = order_lines1
                        if rec.product_type == 'sub39' and len(each.estimation_id.crate_shipping_ids2) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines2.append((0, 0, list1))
                            each.estimation_id.crate_shipping_ids2 = order_lines2
                        if rec.product_type == 'sub40' and len(each.estimation_id.crate_shipping_ids3) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines3.append((0, 0, list1))
                            each.estimation_id.crate_shipping_ids3 = order_lines3
                        if rec.product_type == 'sub41' and len(each.estimation_id.crate_shipping_ids4) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines4.append((0, 0, list1))
                            each.estimation_id.crate_shipping_ids4 = order_lines4
                        if rec.product_type == 'sub42' and len(each.estimation_id.crate_shipping_ids5) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines5.append((0, 0, list1))
                            each.estimation_id.crate_shipping_ids5 = order_lines5
                if each.product.product_type == 'flake_stack':
                    for rec in each.product.line_ids:
                        order_lines1 = [(5, 0, 0)]
                        order_lines2 = [(5, 0, 0)]
                        order_lines3 = [(5, 0, 0)]
                        for order1 in each.estimation_id.flare_stack_ids1:
                            elist1 = ({
                                'estimation_id': order1.estimation_id.id,
                                'product': order1.product.id,
                                'unit_cost': order1.unit_cost,
                                'qty': order1.qty,
                                'uom_id': order1.uom_id.id,
                                'item_code': order1.item_code,
                            })
                            order_lines1.append((0, 0, elist1))
                        for order2 in each.estimation_id.flare_stack_ids2:
                            elist2 = ({
                                'estimation_id': order2.estimation_id.id,
                                'product': order2.product.id,
                                'unit_cost': order2.unit_cost,
                                'qty': order2.qty,
                                'uom_id': order2.uom_id.id,
                                'item_code': order2.item_code,
                            })
                            order_lines2.append((0, 0, elist2))
                        for order3 in each.estimation_id.flare_stack_ids3:
                            elist3 = ({
                                'estimation_id': order3.estimation_id.id,
                                'product': order3.product.id,
                                'unit_cost': order3.unit_cost,
                                'qty': order3.qty,
                                'uom_id': order3.uom_id.id,
                                'item_code': order3.item_code,
                            })
                            order_lines3.append((0, 0, elist3))

                        if rec.product_type == 'sub43' and len(each.estimation_id.flare_stack_ids1) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines1.append((0, 0, list1))
                            each.estimation_id.flare_stack_ids1 = order_lines1
                        if rec.product_type == 'sub44' and len(each.estimation_id.flare_stack_ids2) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines2.append((0, 0, list1))
                            each.estimation_id.flare_stack_ids2 = order_lines2
                        if rec.product_type == 'sub35' and len(each.estimation_id.flare_stack_ids3) == 0:
                            list1 = 0
                            for item in rec.line_ids:
                                estimation = self.estimation_id
                                localdict = {
                                    **self._get_base_local_dict(),
                                    **{
                                        'AP_FBD_PRODUCT_QTY': estimation.ap_qty_1,
                                        'AP_FBL_PRODUCT_QTY': estimation.ap_qty_2,
                                        'AP_AAD_PRODUCT_QTY': estimation.ap_qty_3,
                                        'HP_FBD_PRODUCT_QTY': estimation.hp_qty_1,
                                        'HP_FBL_PRODUCT_QTY': estimation.hp_qty_2,
                                        'HP_AAD_PRODUCT_QTY': estimation.hp_qty_3,
                                    }
                                }
                                localdict.update({
                                    'result': None,})
                                qty = item.product_variant_id.product_tmpl_id._compute_rule(localdict)

                                list1 = ({
                                    'estimation_id': each.id,
                                    'product': item.product_variant_id.id,
                                    'unit_cost': item.product_variant_id.standard_price,
                                    'qty': qty,
                                    'uom_id' : item.uom_id.id,
                                    'item_code': item.product_variant_id.default_code,
                                })
                                order_lines3.append((0, 0, list1))
                            each.estimation_id.flare_stack_ids3 = order_lines3


    def unlink(self):
        for each in self:
            if each.product.product_type == 'ap_flare':
                for rec in each.product.line_ids:
                    if rec.product_type == 'sub1':
                        for i in each.estimation_id.ap_flare_tip_ids1:
                            i.unlink()
                    if rec.product_type == 'sub2':
                        for i in each.estimation_id.ap_flare_tip_ids2:
                            i.unlink()
                    if rec.product_type == 'sub3':
                        for i in each.estimation_id.ap_flare_tip_ids3:
                            i.unlink()
                    if rec.product_type == 'sub4':
                        for i in each.estimation_id.ap_flare_tip_ids4:
                            i.unlink()
            elif each.product.product_type == 'hp_flare':
                for rec in each.product.line_ids:
                    if rec.product_type == 'sub1':
                        for i in each.estimation_id.hp_flare_tip_ids1:
                            i.unlink()
                    if rec.product_type == 'sub2':
                        for i in each.estimation_id.hp_flare_tip_ids2:
                            i.unlink()
                    if rec.product_type == 'sub3':
                        for i in each.estimation_id.hp_flare_tip_ids3:
                            i.unlink()
                    if rec.product_type == 'sub4':
                        for i in each.estimation_id.hp_flare_tip_ids4:
                            i.unlink()
            elif each.product.product_type == 'ap_blower':
                for rec in each.product.line_ids:
                    if rec.product_type == 'sub5':
                        for i in each.estimation_id.ap_blower_ids1:
                            i.unlink()
                    if rec.product_type == 'sub6':
                        for i in each.estimation_id.ap_blower_ids2:
                            i.unlink()
                    if rec.product_type == 'sub7':
                        for i in each.estimation_id.ap_blower_ids3:
                            i.unlink()
                    if rec.product_type == 'sub8':
                        for i in each.estimation_id.ap_blower_ids4:
                            i.unlink()
                    if rec.product_type == 'sub9':
                        for i in each.estimation_id.ap_blower_ids5:
                            i.unlink()
                    if rec.product_type == 'sub10':
                        for i in each.estimation_id.ap_blower_ids6:
                            i.unlink()
                    if rec.product_type == 'sub11':
                        for i in each.estimation_id.ap_blower_ids7:
                            i.unlink()
                    if rec.product_type == 'sub12':
                        for i in each.estimation_id.ap_blower_ids8:
                            i.unlink()
            elif each.product.product_type == 'hp_blower':
                for rec in each.product.line_ids:
                    if rec.product_type == 'sub5':
                        for i in each.estimation_id.hp_blower_ids1:
                            i.unlink()
                    if rec.product_type == 'sub6':
                        for i in each.estimation_id.hp_blower_ids2:
                            i.unlink()
                    if rec.product_type == 'sub7':
                        for i in each.estimation_id.hp_blower_ids3:
                            i.unlink()
                    if rec.product_type == 'sub8':
                        for i in each.estimation_id.hp_blower_ids4:
                            i.unlink()
                    if rec.product_type == 'sub9':
                        for i in each.estimation_id.hp_blower_ids5:
                            i.unlink()
                    if rec.product_type == 'sub10':
                        for i in each.estimation_id.hp_blower_ids6:
                            i.unlink()
                    if rec.product_type == 'sub11':
                        for i in each.estimation_id.hp_blower_ids7:
                            i.unlink()
                    if rec.product_type == 'sub12':
                        for i in each.estimation_id.hp_blower_ids8:
                            i.unlink()
            elif each.product.product_type == 'ap_icp':
                for rec in each.product.line_ids:
                    if rec.product_type == 'sub13':
                        for i in each.estimation_id.ap_icp_ids1:
                            i.unlink()
                    if rec.product_type == 'sub14':
                        for i in each.estimation_id.ap_icp_ids2:
                            i.unlink()
                    if rec.product_type == 'sub15':
                        for i in each.estimation_id.ap_icp_ids3:
                            i.unlink()
                    if rec.product_type == 'sub16':
                        for i in each.estimation_id.ap_icp_ids4:
                            i.unlink()
                    if rec.product_type == 'sub4':
                        for i in each.estimation_id.ap_icp_ids5:
                            i.unlink()
            elif each.product.product_type == 'stands':
                for rec in each.product.line_ids:
                    for i in each.estimation_id.stand_skid_ids:
                        i.unlink()
            elif each.product.product_type == 'pilot':
                for rec in each.product.line_ids:
                    if rec.product_type == 'sub18':
                        for i in each.estimation_id.pilot_misc_ids1:
                            i.unlink()
                    if rec.product_type == 'sub19':
                        for i in each.estimation_id.pilot_misc_ids2:
                            i.unlink()
                    if rec.product_type == 'sub20':
                        for i in each.estimation_id.pilot_misc_ids3:
                            i.unlink()
                    if rec.product_type == 'sub21':
                        for i in each.estimation_id.pilot_misc_ids4:
                            i.unlink()
                    if rec.product_type == 'sub22':
                        for i in each.estimation_id.pilot_misc_ids5:
                            i.unlink()
                    if rec.product_type == 'sub12':
                        for i in each.estimation_id.pilot_misc_ids6:
                            i.unlink()

            elif each.product.product_type == 'hp_pilots':
                for rec in each.product.line_ids:
                    if rec.product_type == 'sub23':
                        for i in each.estimation_id.hp_pilot_ids1:
                            i.unlink()
                    if rec.product_type == 'sub24':
                        for i in each.estimation_id.hp_pilot_ids2:
                            i.unlink()
                    if rec.product_type == 'sub25':
                        for i in each.estimation_id.hp_pilot_ids3:
                            i.unlink()
                    if rec.product_type == 'sub26':
                        for i in each.estimation_id.hp_pilot_ids4:
                            i.unlink()
                    if rec.product_type == 'sub27':
                        for i in each.estimation_id.hp_pilot_ids5:
                            i.unlink()
                    if rec.product_type == 'sub28':
                        for i in each.estimation_id.hp_pilot_ids6:
                            i.unlink()
                    if rec.product_type == 'sub29':
                        for i in each.estimation_id.hp_pilot_ids7:
                            i.unlink()
                    if rec.product_type == 'sub30':
                        for i in each.estimation_id.hp_pilot_ids8:
                            i.unlink()
            elif each.product.product_type == 'ap_pilots':
                for rec in each.product.line_ids:
                    if rec.product_type == 'sub23':
                        for i in each.estimation_id.ap_pilot_ids1:
                            i.unlink()
                    if rec.product_type == 'sub24':
                        for i in each.estimation_id.ap_pilot_ids2:
                            i.unlink()
                    if rec.product_type == 'sub25':
                        for i in each.estimation_id.ap_pilot_ids3:
                            i.unlink()
                    if rec.product_type == 'sub26':
                        for i in each.estimation_id.ap_pilot_ids4:
                            i.unlink()
                    if rec.product_type == 'sub27':
                        for i in each.estimation_id.ap_pilot_ids5:
                            i.unlink()
                    if rec.product_type == 'sub28':
                        for i in each.estimation_id.ap_pilot_ids6:
                            i.unlink()
                    if rec.product_type == 'sub29':
                        for i in each.estimation_id.ap_pilot_ids7:
                            i.unlink()
                    if rec.product_type == 'sub30':
                        for i in each.estimation_id.ap_pilot_ids8:
                            i.unlink()
            elif each.product.product_type == 'pdo':
                for rec in each.product.line_ids:
                    if rec.product_type == 'sub31':
                        for i in each.estimation_id.pdo_instruments_ids1:
                            i.unlink()
                    if rec.product_type == 'sub32':
                        for i in each.estimation_id.pdo_instruments_ids2:
                            i.unlink()
                    if rec.product_type == 'sub33':
                        for i in each.estimation_id.pdo_instruments_ids3:
                            i.unlink()
                    if rec.product_type == 'sub34':
                        for i in each.estimation_id.pdo_instruments_ids4:
                            i.unlink()
            elif each.product.product_type == 'guy':
                for rec in each.product.line_ids:
                    if rec.product_type == 'sub35':
                        for i in each.estimation_id.guy_wire_package_ids:
                            i.unlink()
            elif each.product.product_type == 'acwl':
                for rec in each.product.line_ids:
                    if rec.product_type == 'sub36':
                        for i in each.estimation_id.acwl_ids:
                            i.unlink()
            elif each.product.product_type == 'ir_monitor':
                for rec in each.product.line_ids:
                    for i in each.estimation_id.ir_monitor_ids:
                        i.unlink()
            elif each.product.product_type == 'crate':
                for rec in each.product.line_ids:
                    if rec.product_type == 'sub38':
                        for i in each.estimation_id.crate_shipping_ids1:
                            i.unlink()
                    if rec.product_type == 'sub39':
                        for i in each.estimation_id.crate_shipping_ids2:
                            i.unlink()
                    if rec.product_type == 'sub40':
                        for i in each.estimation_id.crate_shipping_ids3:
                            i.unlink()
                    if rec.product_type == 'sub41':
                        for i in each.estimation_id.crate_shipping_ids4:
                            i.unlink()
                    if rec.product_type == 'sub42':
                        for i in each.estimation_id.crate_shipping_ids5:
                            i.unlink()
            elif each.product.product_type == 'flake_stack':
                for rec in each.product.line_ids:
                    if rec.product_type == 'sub43':
                        for i in each.estimation_id.flare_stack_ids1:
                            i.unlink()
                    if rec.product_type == 'sub44':
                        for i in each.estimation_id.flare_stack_ids2:
                            i.unlink()
                    if rec.product_type == 'sub35':
                        for i in each.estimation_id.flare_stack_ids3:
                            i.unlink()
            result1 =  super(EstimationLines, each).unlink()
            return result1

    def _get_cost(self):
        for each in self:
            each.cost=0
            if each.product.name == 'AP FLARE TIP':
                each.cost = each.estimation_id.ap_flare_tip_ttl
            elif each.product.name == 'HP FLARE TIP':
                each.cost = each.estimation_id.hp_flare_tip_ttl
            elif each.product.name == 'AP BLOWER':
                each.cost = each.estimation_id.ap_blower_ttl
            elif each.product.name == 'HP BLOWER':
                each.cost = each.estimation_id.hp_blower_ttl
            elif each.product.name == 'AP ICP':
                each.cost = each.estimation_id.ap_icp_ttl
            elif each.product.name == 'Stands & Skids':
                each.cost = each.estimation_id.stand_skid_ttl
            elif each.product.name == 'Pilot & Misc Instruments':
                each.cost = each.estimation_id.pilot_misc_ttl
            elif each.product.name == 'HP-Pilots':
                each.cost = each.estimation_id.hp_pilot_ttl
            elif each.product.name == 'AP-Pilots':
                each.cost = each.estimation_id.ap_pilot_ttl
            elif each.product.name == 'PDO Instruments':
                each.cost = each.estimation_id.pdo_instruments_ttl
            elif each.product.name == 'Guy wire package':
                each.cost = each.estimation_id.guy_wire_package_ttl
            elif each.product.name == 'ACWL':
                each.cost = each.estimation_id.acwl_ttl
            elif each.product.name == 'IR MONITORS':
                each.cost = each.estimation_id.ir_monitor_ttl
            elif each.product.name == 'Crate & Shipping':
                each.cost = each.estimation_id.crate_shipping_ttl
            elif each.product.name == 'FLARE STACK':
                each.cost = each.estimation_id.flare_stack_ttl


class EstimationLinesAFT1(models.Model):
    _name='ap.flare.tip1'
    _description = 'AP FLARE TIP'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code',required=True)
    product = fields.Many2one('product.product',required=True)
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost',compute='_get_total_cost')
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    # @api.constrains('product')
    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAFT1, self).unlink()

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAFT1, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesAFT2(models.Model):
    _name='ap.flare.tip2'
    _description = 'AP FLARE TIP'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAFT2, self).unlink()


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAFT2, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesAFT3(models.Model):
    _name='ap.flare.tip3'
    _description = 'AP FLARE TIP'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAFT3, self).unlink()

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAFT3, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAFT4(models.Model):
    _name='ap.flare.tip4'
    _description = 'AP FLARE TIP'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAFT4, self).unlink()


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAFT4, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesHFT1(models.Model):
    _name='hp.flare.tip1'
    _description = 'HP FLARE TIP'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHFT1, self).unlink()

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHFT1, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesHFT2(models.Model):
    _name='hp.flare.tip2'
    _description = 'HP FLARE TIP'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')


    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHFT2, self).unlink()


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHFT2, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesHFT3(models.Model):
    _name='hp.flare.tip3'
    _description = 'HP FLARE TIP'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHFT3, self).unlink()


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHFT3, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesHFT4(models.Model):
    _name='hp.flare.tip4'
    _description = 'HP FLARE TIP'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHFT4, self).unlink()

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHFT4, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAB1(models.Model):
    _name='ap.blower1'
    _description = 'AP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAB1, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAB1, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAB2(models.Model):
    _name='ap.blower2'
    _description = 'AP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAB2, self).write(vals)
        return result

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAB2, self).unlink()


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesAB3(models.Model):
    _name='ap.blower3'
    _description = 'AP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAB3, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAB3, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAB4(models.Model):
    _name='ap.blower4'
    _description = 'AP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAB4, self).write(vals)
        return result


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAB4, self).unlink()


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAB5(models.Model):
    _name='ap.blower5'
    _description = 'AP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAB5, self).write(vals)
        return result


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAB5, self).unlink()


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAB6(models.Model):
    _name='ap.blower6'
    _description = 'AP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAB6, self).write(vals)
        return result


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAB6, self).unlink()


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAB7(models.Model):
    _name='ap.blower7'
    _description = 'AP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAB7, self).write(vals)
        return result

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAB7, self).unlink()

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor



class EstimationLinesAB8(models.Model):
    _name='ap.blower8'
    _description = 'AP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAB8, self).write(vals)
        return result


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAB8, self).unlink()


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesHP1(models.Model):
    _name='hp.blower1'
    _description = 'HP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHP1, self).write(vals)
        return result

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHP1, self).unlink()


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesHP2(models.Model):
    _name='hp.blower2'
    _description = 'HP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHP2, self).write(vals)
        return result

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHP2, self).unlink()


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesHP3(models.Model):
    _name='hp.blower3'
    _description = 'HP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost



    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHP3, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHP3, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesHP4(models.Model):
    _name='hp.blower4'
    _description = 'HP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost



    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHP4, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHP4, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesHP5(models.Model):
    _name='hp.blower5'
    _description = 'HP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost



    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHP5, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHP5, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesHP6(models.Model):
    _name='hp.blower6'
    _description = 'HP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHP6, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHP6, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesHP7(models.Model):
    _name='hp.blower7'
    _description = 'HP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHP7, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHP7, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesHP8(models.Model):
    _name='hp.blower8'
    _description = 'HP BLOWER'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHP8, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHP8, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAI1(models.Model):
    _name='ap.icp1'
    _description = 'AP ICP'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAI1, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAI1, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAI2(models.Model):
    _name='ap.icp2'
    _description = 'AP ICP'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAI2, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAI2, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAI3(models.Model):
    _name='ap.icp3'
    _description = 'AP ICP'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAI3, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAI3, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAI4(models.Model):
    _name='ap.icp4'
    _description = 'AP ICP'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAI4, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAI4, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAI5(models.Model):
    _name='ap.icp5'
    _description = 'AP ICP'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAI5, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAI5, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesSS(models.Model):
    _name='stands.skids'
    _description = 'Stands & Skids'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesSS, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesSS, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesPMI1(models.Model):
    _name='pilot.misc1'
    _description = 'Pilot & Misc Instruments'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesPMI1, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesPMI1, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesPMI2(models.Model):
    _name='pilot.misc2'
    _description = 'Pilot & Misc Instruments'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesPMI2, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesPMI2, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesPMI3(models.Model):
    _name='pilot.misc3'
    _description = 'Pilot & Misc Instruments'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesPMI3, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesPMI3, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesPMI4(models.Model):
    _name='pilot.misc4'
    _description = 'Pilot & Misc Instruments'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesPMI4, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesPMI4, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesPMI5(models.Model):
    _name='pilot.misc5'
    _description = 'Pilot & Misc Instruments'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesPMI5, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesPMI5, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesPMI6(models.Model):
    _name='pilot.misc6'
    _description = 'Pilot & Misc Instruments'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesPMI6, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesPMI6, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesHPP1(models.Model):
    _name='hp.pilot1'
    _description = 'HP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    retail = fields.Float('Retail')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHPP1, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHPP1, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesHPP2(models.Model):
    _name='hp.pilot2'
    _description = 'HP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    retail = fields.Float('Retail')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHPP2, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHPP2, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesHPP3(models.Model):
    _name='hp.pilot3'
    _description = 'HP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    retail = fields.Float('Retail')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHPP3, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHPP3, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesHPP4(models.Model):
    _name='hp.pilot4'
    _description = 'HP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    retail = fields.Float('Retail')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')


    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHPP4, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHPP4, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesHPP5(models.Model):
    _name='hp.pilot5'
    _description = 'HP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    retail = fields.Float('Retail')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHPP5, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHPP5, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesHPP6(models.Model):
    _name='hp.pilot6'
    _description = 'HP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    retail = fields.Float('Retail')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHPP6, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHPP6, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesHPP7(models.Model):
    _name='hp.pilot7'
    _description = 'HP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    retail = fields.Float('Retail')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHPP7, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHPP7, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesHPP8(models.Model):
    _name='hp.pilot8'
    _description = 'HP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    retail = fields.Float('Retail')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesHPP8, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesHPP8, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAPP1(models.Model):
    _name='ap.pilot1'
    _description = 'AP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAPP1, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAPP1, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesAPP2(models.Model):
    _name='ap.pilot2'
    _description = 'AP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code



    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAPP2, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAPP2, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAPP3(models.Model):
    _name='ap.pilot3'
    _description = 'AP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAPP3, self).write(vals)
        return result

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAPP3, self).unlink()


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesAPP4(models.Model):
    _name='ap.pilot4'
    _description = 'AP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product')
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAPP4, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAPP4, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAPP5(models.Model):
    _name='ap.pilot5'
    _description = 'AP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAPP5, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAPP5, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAPP6(models.Model):
    _name='ap.pilot6'
    _description = 'AP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAPP6, self).write(vals)
        return result

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAPP6, self).unlink()


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesAPP7(models.Model):
    _name='ap.pilot7'
    _description = 'AP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code



    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAPP7, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAPP7, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesAPP8(models.Model):
    _name='ap.pilot8'
    _description = 'AP-Pilots'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesAPP8, self).write(vals)
        return result

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesAPP8, self).unlink()


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EstimationLinesPDOI1(models.Model):
    _name='pdo.instruments1'
    _description = 'PDO Instruments'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesPDOI1, self).write(vals)
        return result

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesPDOI1, self).unlink()


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesPDOI2(models.Model):
    _name='pdo.instruments2'
    _description = 'PDO Instruments'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesPDOI2, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesPDOI2, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesPDOI3(models.Model):
    _name='pdo.instruments3'
    _description = 'PDO Instruments'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesPDOI3, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesPDOI3, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesPDOI4(models.Model):
    _name='pdo.instruments4'
    _description = 'PDO Instruments'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesPDOI4, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesPDOI4, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesGWP(models.Model):
    _name='guy.wire.package'
    _description = 'Guy wire package'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesGWP, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesGWP, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesACWL(models.Model):
    _name='main.acwl'
    _description = 'ACWL'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')


    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesACWL, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesACWL, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesIRM(models.Model):
    _name='ir.monitors'
    _description = 'IR MONITORS'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesIRM, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesIRM, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesCS1(models.Model):
    _name = 'crate.shipping1'
    _description = 'Crate & Shipping'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesCS1, self).unlink()



    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesCS1, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesCS2(models.Model):
    _name='crate.shipping2'
    _description = 'Crate & Shipping'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code

    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesCS2, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesCS2, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesCS3(models.Model):
    _name='crate.shipping3'
    _description = 'Crate & Shipping'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesCS3, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesCS3, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesCS4(models.Model):
    _name='crate.shipping4'
    _description = 'Crate & Shipping'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesCS4, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesCS4, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesCS5(models.Model):
    _name='crate.shipping5'
    _description = 'Crate & Shipping'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesCS5, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesCS5, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesFS1(models.Model):
    _name='flare.stack1'
    _description = 'FLARE STACK'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesFS1, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesFS1, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesFS2(models.Model):
    _name='flare.stack2'
    _description = 'FLARE STACK'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesFS2, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesFS2, self).write(vals)
        return result

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor

class EstimationLinesFS3(models.Model):
    _name='flare.stack3'
    _description = 'FLARE STACK'

    estimation_id = fields.Many2one('crm.estimation')
    qty = fields.Float('Quantity', default=1.00)
    item_code = fields.Char('Item Code')
    product = fields.Many2one('product.product',required=True)
    unit_cost = fields.Float('Cost')
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    manual_change_qty = fields.Boolean('Qty Manually Changed ',readonly=1,default=False)
    manual_change_up = fields.Boolean('Unit Price Manually Changed ',readonly=1,default=False)
    uom_id = fields.Many2one('uom.uom',string='UOM')

    def _get_base_local_dict(self):
        return {
            'float_round': float_round
        }

    @api.onchange('product')
    def onchange_line(self):
        for each in self:
            localdict = {
                **self._get_base_local_dict(),
                **{
                    'AP_FBD_PRODUCT_QTY': each.estimation_id.ap_qty_1,
                    'AP_FBL_PRODUCT_QTY': each.estimation_id.ap_qty_2,
                    'AP_AAD_PRODUCT_QTY': each.estimation_id.ap_qty_3,
                    'HP_FBD_PRODUCT_QTY': each.estimation_id.hp_qty_1,
                    'HP_FBL_PRODUCT_QTY': each.estimation_id.hp_qty_2,
                    'HP_AAD_PRODUCT_QTY': each.estimation_id.hp_qty_3,
                }
            }
            localdict.update({
                'result': None, })
            if each.product:
                each.qty = each.product.product_tmpl_id._compute_rule(localdict)
                each.uom_id = each.product.uom_id.id
                each.item_code = each.product.default_code


    def _get_total_cost(self):
        for each in self:
            each.total_cost = each.qty * each.unit_cost


    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EstimationLinesFS3, self).unlink()


    def write(self, vals):
        if vals.get('qty'):
            vals['manual_change_qty'] = True
        if vals.get('unit_cost'):
            vals['manual_change_up'] = True
        result = super(EstimationLinesFS3, self).write(vals)
        return result


    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor


class EarlierRevisionSummary(models.Model):
    _name = 'earlier.revision.summary'
    _description = 'Earlier Revision Summary'

    name = fields.Char('Revisions')
    earlier_revisions = fields.Char('Earlier Revisions')
    cost = fields.Float('Amount',compute='_get_cost',digits=(12, 3))
    wtd_perc = fields.Float('Percentage(%)',compute='_get_wtd_perc',digits=(12, 3))
    remarks = fields.Char('Remarks')
    earlier_revisions_obj_sale = fields.Many2one('sale.order')
    earlier_revisions_obj = fields.Many2one('crm.estimation')
    earlier_revisions_obj_prev = fields.Many2one('crm.estimation')
    uom_id = fields.Many2one('uom.uom',string='UOM')


    def _get_cost(self):
        for each in self:
            estimation_obj = self.env['crm.estimation'].search([('estimation_revision','=',each.name)])
            for est in estimation_obj:
                each.cost = est.total_selling_price

    def unlink(self):
        for each in self:
            if each.qty == 0:
                raise ValidationError('Product with quantity zero cannot be deletd')
            else:
                return super(EarlierRevisionSummary, self).unlink()


    def _get_wtd_perc(self):
        for each in self:
            each.wtd_perc = 0
            if each.cost > 0 and each.earlier_revisions_obj.total_selling_price > 0:
                each.wtd_perc = each.cost / each.earlier_revisions_obj.total_selling_price
                # each.wtd_perc = each.cost / sum(data.cost for data in each.earlier_revisions_obj.earlier_revisions_summ_ids if data.cost > 0)

    @api.onchange('uom_id')
    def onchange_uom_id(self):
        for each in self:
            if each.uom_id:
                # the unit price is in a different uom
                uom_factor = each.product.uom_id._compute_price(each.unit_cost, each.uom_id)
                each.unit_cost = uom_factor
            else:
                uom_factor = 1.0
                each.unit_cost = uom_factor
