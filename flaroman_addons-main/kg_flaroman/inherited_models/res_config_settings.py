# -*- coding: utf-8 -*-
from odoo import fields, models
from ast import literal_eval

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    gm_user_id = fields.Many2one('hr.employee', string='General Manager')
    notification_user_ids = fields.Many2many('res.users', help="Select the users for sending email notifications.")

    def set_values(self):
        res = super(ResConfigSettings, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param('kg_flaroman.gm_user_id',int(self.gm_user_id.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_flaroman.notification_user_ids', self.notification_user_ids.ids)
        # self.env['ir.config_parameter'].sudo().set_param('kg_flaroman.notification_user_ids', int(self.notification_user_ids.ids))
        return res

    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        get_param = self.env['ir.config_parameter'].sudo().get_param
        res['gm_user_id'] = int(get_param('kg_flaroman.gm_user_id'))
        user_ids = get_param('kg_flaroman.notification_user_ids')
        user_list = []
        if user_ids:
            for data in literal_eval(user_ids):
                users = self.env['res.users'].search([('id', '=', data)])
                user_list.append(users.id)
        if len(user_list)!=0:
            res.update({
                'notification_user_ids': [(6, 0, user_list)],
            })
        return res