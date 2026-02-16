# -*- coding: utf-8 -*-
# See LICENSE file for full copyright and licensing details.

import time,datetime
from datetime import date, datetime, timedelta
from odoo.exceptions import ValidationError
from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError



class CopyEstimationWizard(models.TransientModel):
    _name = "copy.estimation.wizard"



    select_lead            = fields.Many2one('crm.lead', string='Copy to Opportunity')
    copy_lead            = fields.Many2one('crm.lead', string='Copy from Opportunity')
    estimation_ids         = fields.Many2many('crm.estimation', string='Select The Estimation' ,domain="[('opportunity_id','=',copy_lead)]")

    def copy_confirm(self, default=None):
        for est in self:
            for each in self.estimation_ids:
                default = dict(default or {})
                default.update({
                    'org_est_id': False,
                    'copy1': True,
                    'estimation_revision': 'REV0',
                })

                new_est = each.copy(default)
                new_est.org_est_id = False
                new_est.opportunity_id = est.select_lead.id

