from odoo import fields, models, api


class IrAttachment(models.Model):
    _inherit = 'ir.attachment'
    _description = 'Attachment'

    @api.model
    def create(self, values):
        # Add code here
        values['public'] = True
        return super(IrAttachment, self).create(values)
