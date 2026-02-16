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

class CustomProject(models.Model):
    _name = 'custom.project'
    _description = 'Project'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Description', required=True, copy=True)
    number = fields.Char('Number')
    total_hours = fields.Float('Total Hours', compute='_get_total_hours')
    extra_hours = fields.Float('Extra Hours Taken', compute='_get_total_hours')
    task_ids = fields.One2many('custom.task', 'project_id', copy=True, ondelete='cascade')
    timesheet_ids = fields.One2many('custom.timesheet', 'project_id', copy=False, ondelete='cascade')
    dept_time_ids = fields.One2many('custom.dept.time', 'project_id', copy=True, ondelete='cascade')
    team_id = fields.Many2one('crm.team')
    progress = fields.Float("Progress", compute='_compute_progress_hours',  group_operator="avg", help="Display progress of current task.", copy=True)
    company_id = fields.Many2one('res.company', string='Company', required=True, readonly=True, default=lambda self: self.env.company, copy=True)
    currency_id = fields.Many2one(related="company_id.currency_id", string="Currency", readonly=True, store=True, compute_sudo=True, copy=True)
    amount_total = fields.Monetary(string='Total', readonly=True, compute='_amount_all', tracking=4)
    created_employee = fields.Many2one('hr.employee', string='Employee',compute='_get_current_employee')
    active = fields.Boolean(default=True,string='Active')

    def action_duplicate(self):
        for res in self.browse(self.env.context['active_ids']):
            res.copy()

    @api.returns('self', lambda value: value.id)
    def copy(self, default=None):
        default = dict(default or {})
        default.update(
            name=_("%s (copy)") % (self.name or ''))
        return super(CustomProject, self).copy(default)

    # @api.constrains('task_ids','total_hours')
    # def _onchange_total_hours(self):
    #     for each in self:
    #         ttl_project_hrs = sum(task.total_hours for task in each.task_ids)
    #         if ttl_project_hrs > each.total_hours:
    #             raise ValidationError('The total task hours should not be greater than project hours...')

    def _get_current_employee(self):
        for project in self:
            project.created_employee = self.env['hr.employee'].search([('user_id', '=', project.create_uid.id)])

    def _get_total_hours(self):
        for project in self:
            if len(project.dept_time_ids) != 0:
                total_hours = sum(each.total_hours for each in project.dept_time_ids)
                project.total_hours = total_hours
                project.extra_hours = 0
                if total_hours != project.amount_total:
                    if project.amount_total > total_hours:
                        project.extra_hours = project.amount_total - total_hours
            else:
                project.total_hours = 0
                project.extra_hours = 0

    @api.depends('timesheet_ids.unit_amount')
    def _amount_all(self):
        for project in self:
            amount_total = sum(each.unit_amount for each in project.timesheet_ids)
            project.update({
                'amount_total': amount_total,
            })

    @api.model
    def create(self, vals):
        create_result = super(CustomProject, self).create(vals)
        create_result.number = self.env['ir.sequence'].next_by_code('custom.project') or '/'
        return create_result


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


class CustomTask(models.Model):
    _name = 'custom.task'
    _description = 'Task'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Description', copy=True)
    number = fields.Char('Number')
    date = fields.Date('Date',  default=fields.Date.context_today, copy=True)
    total_hours = fields.Float('Hours', copy=True)
    project_id = fields.Many2one('custom.project')


    @api.model
    def create(self, vals):
        create_result = super(CustomTask, self).create(vals)
        create_result.number = self.env['ir.sequence'].next_by_code('custom.task') or '/'
        return create_result

class CustomDepartmentTime(models.Model):
    _name = 'custom.dept.time'
    _description = 'Total Hours'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    department_id = fields.Many2one('hr.department',string='Department')
    total_hours = fields.Float('Total Hours', copy=True)
    project_id = fields.Many2one('custom.project')
    rfq_id = fields.Many2one('custom.rfq')

    @api.onchange('department_id')
    def _onchange_total_hours(self):
        for each in self:
            each.total_hours = each.department_id.number_of_hours
