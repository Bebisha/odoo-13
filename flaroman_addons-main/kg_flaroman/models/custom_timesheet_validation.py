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
from odoo.tools import float_round, UserError, re


class CustomTimesheetValidationWizard(models.TransientModel):
    _name = 'custom.timesheet.validation'
    _description = 'Timesheet Validation'

    validation_from_date = fields.Date('Validate From')
    validation_date = fields.Date('Validate up to', required=1)
    validation_line_ids = fields.One2many('custom.timesheet.validation.line', 'validation_id')

    @api.onchange('validation_from_date','validation_date')
    def _onchange_date(self):
        for each in self:
            print('----------------------------------------------------------------------------------',each.validation_from_date)
            if each.validation_from_date:
                custom_timesheet_ids = self.env['custom.timesheet'].search([('validated', '=', False), ('date', '>=', each.validation_from_date),('date', '<=', each.validation_date)])
            else:
                custom_timesheet_ids = self.env['custom.timesheet'].search([('validated', '=', False), ('date', '<=', each.validation_date)])
            # for each2 in custom_timesheet_ids:
            #     each.validation_line_ids = (0, 0, {'employee_id': each2.employee_id.id})
                # validation = self.env['custom.timesheet.validation.line'].create({
                #     {'employee_id': each2.employee_id.id,
                #      }
                # })

    def action_validate(self):
        domain = False
        self.validation_line_ids.filtered('validate').write({'timesheet_validated': self.validation_date})
        manager_emails = {}
        for each in self.validation_line_ids:
            if each.validate == True:
                if each.sudo().employee_id.user_id.id == self.env.user.id:
                    raise ValidationError('Sorry...You cannot validate your own timesheets..')
                if self.validation_from_date:
                    custom_timesheet_ids = self.env['custom.timesheet'].search([('validated', '=', False),('employee_id', '=', each.employee_id.id),('date', '>=', self.validation_from_date),('date', '<=', self.validation_date)])
                else:
                    custom_timesheet_ids = self.env['custom.timesheet'].search([('validated', '=', False),('employee_id', '=', each.employee_id.id),('date', '<=', self.validation_date)])


                for timesheet in custom_timesheet_ids:
                    # if timesheet.validated == False:
                    # if  timesheet.employee_id.parent_id.user_id.id == self.env.user.id or timesheet.dept_manager_id.user_id.id == self.env.user.id:
                    if  timesheet.employee_id.parent_id.user_id.id == self.env.user.id:
                        timesheet.validated = True
                        get_param = self.env['ir.config_parameter'].sudo().get_param
                        manager_id = self.env['hr.employee'].search([('id', '=', int(get_param('kg_flaroman.gm_user_id')))])
                        if manager_id in manager_emails:
                            mail_content = "<br/> Employee : "+ timesheet.employee_id.name + " , Timesheet : " + \
                                           str(timesheet.name) + " ,Hours Spend : " + str(timesheet.unit_amount) + " <span style='background:green;color:white;border:1px solid green;'>Is Validated</span>"
                            print("if", mail_content, manager_emails)
                            manager_emails[manager_id]['mail_content'] = manager_emails[manager_id]['mail_content'] + mail_content
                        else:
                            manager_emails[manager_id] = {}
                            mail_content = "  Sir, <br>The timesheet of  employees are listed below <br/><br/><br/> Employee : " + \
                                           timesheet.employee_id.name + " , Timesheet : " + \
                                           str(timesheet.name) + " ,Hours Spend : " + str(timesheet.unit_amount) + " <span style='background:green;color:white;border:1px solid green;'>Is Validated</span>"
                            print("else", mail_content, manager_emails)
                            manager_emails[manager_id]['mail_content'] = mail_content


                    else:
                        # raise ValidationError('Only department manager or employee manager can validate timesheet...')
                        raise ValidationError('Only employee manager can validate timesheet...')
                    print(manager_emails)
        for key, value in manager_emails.items():
            print(value)
            print(key)
            main_content = {
                'subject': _('Validation of Timesheet - %s') % (fields.Date.today()),
                'author_id': self.env.user.partner_id.id,
                'body_html': value['mail_content'],
                'email_to': key.work_email,
            }
            self.env['mail.mail'].create(main_content).send()
        return {'type': 'ir.actions.act_window_close'}


class ValidationWizardLine(models.TransientModel):
    _name = 'custom.timesheet.validation.line'
    _description = 'Timesheet Validation Line'

    timesheet_validated = fields.Date('Validated Date')
    validation_id = fields.Many2one('custom.timesheet.validation', required=True, ondelete='cascade')
    employee_id = fields.Many2one('hr.employee', string="Employee", required=True, ondelete='cascade')
    dept_manager_id = fields.Many2one('hr.employee', string='Department Manager',related='employee_id.department_id.manager_id')
    manager_id = fields.Many2one('hr.employee', string='Employee Manager',related='employee_id.parent_id')
    validate = fields.Boolean(default=True, help="Validate this employee's timesheet up to the chosen date")
