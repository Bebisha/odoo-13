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
from odoo.tools import float_round, UserError, relativedelta
from odoo.addons.web_grid.models.models import END_OF, STEP_BY, START_OF


class CustomTimesheet(models.Model):
    _name = 'custom.timesheet'
    _description = 'Timesheet'
    _order = 'date desc, id desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    @api.model
    def _default_user(self):
        return self.env.context.get('user_id', self.env.user.id)

    name = fields.Char('Description', copy=True)
    date_timesheet = fields.Date('Date', required=True, index=True, default=fields.Date.context_today, copy=True)
    date = fields.Date('Date', required=True, index=True, default=fields.Date.context_today, copy=True)
    amount = fields.Monetary('Amount', required=True, default=0.0, copy=True)
    unit_amount = fields.Float('Spent Hours', default=0.0, copy=True)
    employee_id = fields.Many2one('hr.employee', string='Employee', domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]")
    user_id = fields.Many2one('res.users', string='Prepared By', default=_default_user)
    company_id = fields.Many2one('res.company', string='Company', required=True, readonly=True, default=lambda self: self.env.company, copy=True)
    currency_id = fields.Many2one(related="company_id.currency_id", string="Currency", readonly=True, store=True, compute_sudo=True, copy=True)
    project_quotation = fields.Selection([('project', 'Project'),('rfq', 'RFQ')],default='project',string="Project/RFQ",tracking=True, copy=True)
    project_id = fields.Many2one('custom.project', string='Project')
    task_id = fields.Many2one('custom.task', string='Task',domain="[('project_id', '=', project_id)]")
    rfq_id = fields.Many2one('custom.rfq', string='RFQ')
    team_id = fields.Many2one('crm.team', string='Team', compute='_onchange_rfq_project')
    department_id = fields.Many2one('hr.department',string='Department',related='employee_id.department_id')
    total_hours = fields.Float('Total Hours' , copy=True, compute='_onchange_rfq_project')
    # state = fields.Selection([('draft', 'Draft'),('approved', 'Approved')],default='draft',string="Status",tracking=True, copy=True)
    remarks = fields.Char('Remarks', copy=True)
    validated = fields.Boolean(default=False,string='Validated')
    # time_type = fields.Selection([('minutes', 'Minutes'),('hours', 'Hours')],default='minutes',required=True,string="Type",tracking=True, copy=True)
    dept_manager_id = fields.Many2one('hr.employee', string='Department Manager',related='department_id.manager_id')

    def action_duplicate(self):
        for res in self.browse(self.env.context['active_ids']):
            res.copy()

    @api.returns('self', lambda value: value.id)
    def copy(self, default=None):
        default = dict(default or {})
        default.update(
            name=_("%s (copy)") % (self.name or ''))
        return super(CustomTimesheet, self).copy(default)

    def action_validate_timesheet(self):
        if self.env.context.get('grid_anchor'):
            anchor = fields.Date.from_string(self.env.context['grid_anchor'])
        else:
            anchor = date.today() + relativedelta(weeks=-1, days=1, weekday=0)
        span = self.env.context.get('grid_range', 'week')
        validate_to = anchor + END_OF[span]

        if not self:
            raise UserError(_("There aren't any timesheet to validate"))

        domain = self.env['ir.rule']._compute_domain(self._name, 'write')  # can write on the timesheet of team employee or all
        if self.user_has_groups('kg_flaroman.group_timesheet_admin'):
            employees = self.filtered_domain(domain or []).mapped('employee_id')
        else:
            employees = []
            for each in self:
                if each.validated == False:
                    employees.append(each.employee_id)

            employees = set(employees)

        if not employees:
            raise UserError(_('All selected timesheets for which you are indicated as responsible are already validated.'))
        validation = self.env['custom.timesheet.validation'].create({
            'validation_date': validate_to,
            'validation_line_ids': [
                (0, 0, {'employee_id': employee.id}) for employee in employees
            ]
        })

        return {
            'name': _('Validate the timesheets'),
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_model': 'custom.timesheet.validation',
            'res_id': validation.id,
            'views': [(False, 'form')],
        }

    @api.depends('project_quotation','project_id','rfq_id')
    def _onchange_rfq_project(self):
        for each in self:
            if each.project_quotation == 'rfq':
                each.team_id = each.rfq_id.team_id.id
                each.total_hours = each.rfq_id.total_hours
            if each.project_quotation == 'project':
                each.team_id = each.project_id.team_id.id
                each.total_hours = each.project_id.total_hours
                if each.task_id:
                    each.total_hours = each.task_id.total_hours

    @api.constrains('unit_amount')
    def _onchange_unit_amount(self):
        for each in self:
            print(' ',each.unit_amount)
            if each.unit_amount < 0.25:
                raise ValidationError('Minimum time should be 15 minutes...')
            if each.unit_amount > 10:
                raise ValidationError('The total task hours should not be greater than 10 hours...')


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

    @api.model
    def create(self, vals):
        create_result = super(CustomTimesheet, self).create(vals)
        if create_result.project_quotation == 'rfq':
            create_result.name = str(create_result.rfq_id.name) + self.env['ir.sequence'].next_by_code('custom.timesheet') or '/'
        if create_result.project_quotation == 'project':
            create_result.name = str(create_result.project_id.name) + self.env['ir.sequence'].next_by_code('custom.timesheet') or '/'
        return create_result

    # def write(self, vals):
    #     if vals.get('unit_amount') and self.progress > 90 and self.state == 'draft':
    #         raise ValidationError('Timesheet need to be approved to proceed further...')
    #     write_result = super(CustomTimesheet, self).write(vals)
    #     return write_result

