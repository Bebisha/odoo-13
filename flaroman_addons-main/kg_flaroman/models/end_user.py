#-*- coding: utf-8 -*-

from odoo import models, fields, api
from datetime import datetime
from odoo.modules.module import get_module_resource
import base64


class EndUser(models.Model):
    _name = 'kg.end.user'
    _description = 'End User'

    name = fields.Char('Name',required=True)
    street = fields.Char('Street')
    street2 = fields.Char('Street2')
    zip = fields.Char('Zip', change_default=True)
    city = fields.Char('City')
    state_id = fields.Many2one("res.country.state", string='State')
    country_id = fields.Many2one('res.country', string='Country',required=True)