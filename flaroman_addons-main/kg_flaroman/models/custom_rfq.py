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

class CustomRFQ(models.Model):
    _name = 'custom.rfq'
    _description = 'RFQ'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Description', required=True, copy=True)
    number = fields.Char('Number', copy=True)
    total_hours = fields.Float('Total Hours', copy=True, compute='_get_total_hours')
    team_id = fields.Many2one('crm.team', copy=True)
    timesheet_ids = fields.One2many('custom.timesheet', 'rfq_id', copy=False, ondelete='cascade')
    progress = fields.Float("Progress", compute='_compute_progress_hours',  group_operator="avg", help="Display progress of current task.", copy=True)
    company_id = fields.Many2one('res.company', string='Company', required=True, readonly=True, default=lambda self: self.env.company, copy=True)
    currency_id = fields.Many2one(related="company_id.currency_id", string="Currency", readonly=True, store=True, compute_sudo=True, copy=True)
    amount_total = fields.Monetary(string='Total', readonly=True, compute='_amount_all', tracking=4)
    active = fields.Boolean(default=True,string='Active')
    dept_time_ids = fields.One2many('custom.dept.time', 'rfq_id', copy=True, ondelete='cascade')
    created_employee = fields.Many2one('hr.employee', string='Employee',compute='_get_current_employee')

    def action_duplicate(self):
        for res in self.browse(self.env.context['active_ids']):
            res.copy()

    @api.returns('self', lambda value: value.id)
    def copy(self, default=None):
        default = dict(default or {})
        default.update(
            name=_("%s (copy)") % (self.name or ''))
        return super(CustomRFQ, self).copy(default)


    def _get_current_employee(self):
        for project in self:
            project.created_employee = self.env['hr.employee'].search([('user_id', '=', project.create_uid.id)])

    def _get_total_hours(self):
        for project in self:
            if len(project.dept_time_ids) != 0:
                project.total_hours = sum(each.total_hours for each in project.dept_time_ids)
            else:
                project.total_hours = 0

    @api.onchange('department_id')
    def _onchange_department(self):
        for project in self:
            project.total_hours = project.department_id.number_of_hours


    @api.depends('timesheet_ids.unit_amount')
    def _amount_all(self):
        for rfq in self:
            amount_total = sum(each.unit_amount for each in rfq.timesheet_ids)
            rfq.update({
                'amount_total': amount_total,
            })


    @api.depends('timesheet_ids', 'total_hours')
    def _compute_progress_hours(self):
        for line in self:
            line.progress = 0.0
            # timesheet_project_obj = self.env['custom.timesheet'].search([('project_id', '=', line.id)])
            total_hours = sum(each.unit_amount for each in line.timesheet_ids)
            if (total_hours > 0.0) and (line.total_hours > 0.0):
                if total_hours > line.total_hours:
                    line.progress = 100
                else:
                    line.progress = round(100.0 * total_hours / line.total_hours, 2)
            else:
                line.progress = 0.0

    @api.model
    def create(self, vals):
        create_result = super(CustomRFQ, self).create(vals)
        create_result.number = self.env['ir.sequence'].next_by_code('custom.rfq') or '/'
        return create_result

