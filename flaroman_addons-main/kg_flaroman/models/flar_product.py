#-*- coding: utf-8 -*-

from odoo import models, fields, api
from datetime import datetime
from odoo.modules.module import get_module_resource
import base64

# from odoo.tools import safe_eval
from odoo.tools.safe_eval import safe_eval
from odoo.exceptions import ValidationError


class FlarProducts(models.Model):
    _name = 'flare.category'
    _description = 'Category'

    name = fields.Char('Category Name')
    parent_id = fields.Many2one('flare.category','Parent Category')



class FlarProducts(models.Model):
    _name = 'flare.product'
    _description = 'Products'


    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company.id)
    name = fields.Char('Name',required=True)
    product_type = fields.Selection([('ap_flare', 'AP FLARE TIP'), ('hp_flare', 'HP FLARE TIP'),
                              ('ap_blower', 'AP BLOWER'), ('hp_blower', 'HP BLOWER'),
                              ('ap_icp', 'AP ICP'), ('stands', 'Stands & Skids'),
                              ('pilot', 'Pilot & Misc Instruments'), ('hp_pilots', 'HP-Pilots'),
                              ('ap_pilots', 'AP-Pilots'), ('pdo', 'PDO Instruments'),
                              ('guy', 'Guy wire package'),('ap_stack', 'AP FLARE STACK PER POUND'),
                              ('hp_stack', 'HP FLARE STACK PER POUND'),('acwl', 'ACWL'),('ir_monitor', 'IR MONITORS'),
                              ('crate', 'Crate & Shipping'),('flake_stack', 'FLARE STACK ')], string='Type',required=True)
    description = fields.Char('Description')
    item_code = fields.Char('Item Code',copy=False)
    category = fields.Many2one('flare.category','Category')
    line_ids = fields.Many2many('flare.subproduct',string='Products')

    @api.constrains('item_code')
    def _check_item_code(self):
        for each in self:
            flare_product_count = self.env['flare.product'].search_count([('item_code', '=', each.item_code),('id','!=',each.id)])
            if flare_product_count > 0:
                raise ValidationError('Exists ! Already a item code exists in this name')

class FlarSubProducts(models.Model):
    _name = 'flare.subproduct'
    _description = 'Sub Products'

    name = fields.Char('Name')
    code = fields.Char('Item Code',required=True,copy=False)
    product_uom = fields.Many2one('uom.uom', string='Unit of Measure')
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company.id)
    description = fields.Char('Description')
    line_ids = fields.Many2many('product.product',string='Meterials')
    flare_id = fields.Many2one('flare.product')
    flare_category = fields.Many2one('flare.category')
    product_type = fields.Selection([('sub1', 'WINDSHROUD (3 MM THK)'), ('sub2', 'FLARE TIP (9 MM THK MAIN BODY)'),
                                     ('sub3', 'AIR RISER (6 MM THK MAIN BODY)'), ('sub4', 'LABOUR'),
                                     ('sub5', 'API 560 BLOWER SYSTEM'), ('sub6', 'Typical Blower Prices'),
                                     ('sub7', 'Eexd Motor Prices'), ('sub8', 'Filter Access Platform/Ladder'),
                                     ('sub9', 'VFD MoSiemen Motor'), ('sub10', 'VFD for Blower Motor'),
                                     ('sub11', 'AIRLINE'), ('sub12', 'Miscelaneous'),
                                     ('sub13', 'Baliga ICP TO PDO Specifications C/W 316SS Enclosure'), ('sub14', 'Enclosure'),
                                     ('sub15', 'ICP Enclosure Internal Components'), ('sub16', 'Adapters, Flex Conduits, GUAs'),
                                     ('sub17', 'Stands & Skids'), ('sub18', 'AWL'),
                                     ('sub19', 'HTF Purge Loose Instruments TQ5 B16'), ('sub20', 'IR'),
                                     ('sub21', 'Spares'), ('sub22', 'Airline/Support'),
                                     ('sub23', 'Flaroman Pilot Ignitors Model 2000'), ('sub24', 'Flaroman Pilot Model RF-2000-WS-TC-SI'),
                                     ('sub25', 'Pilot/FFG Manifold Material'), ('sub26', 'Pilot FFG/Extra Themowell Adder Material'),
                                     ('sub27', 'Thermocouple System'), ('sub28', 'Ignitor Power Supply'),
                                     ('sub29', 'Pilot  FFG Adder Labour'), ('sub30', 'MISC Labour'),
                                     ('sub31', '316SS NPT Valves And Instrumentation'), ('sub32', '316SS Instrumentation Piping/Fittings/Flanges'),
                                     ('sub33', '316SS Swagelock Fittings/Tubing'), ('sub34', 'Labour/NDE To Weld Pipe Spools'),
                                     ('sub35', ' GUY Wired And Hardware'), ('sub36', 'Aircraft Warning Light Package'),
                                     ('sub37', 'IR Monitors'), ('sub38', 'Material/Labour To Crate Flare TIP/Pilots/TCS/Manifold'),
                                     ('sub39', 'Material/Labour To Crate ICP/Instrument Skid'), ('sub40', 'Material/Labour To Crate Cable/Hardware/Wire/Conduit/Bolting/etc.'),
                                     ('sub41', 'MISC Flare System Freight'), ('sub42', 'MISC Flare System Freight To Oman Port'),
                                     ('sub43', 'Material'),('sub44', '1 - Pilot Line/2 - FFG Line')
                                     ], string='Sub Type',required=True)


    @api.constrains('code')
    def _check_item_code(self):
        for each in self:
            flare_sub_product_count = self.env['flare.subproduct'].search_count([('code', '=', each.code),('id','!=',each.id)])
            if flare_sub_product_count > 0:
                raise ValidationError('Exists ! Already a item code exists in this name')

class ProductProduct(models.Model):
    _inherit = 'product.product'

    flare_id = fields.Many2one('flare.subproduct')
    product_id = fields.Many2one('product.product')
    # default_code = fields.Char('Internal Reference', index=True, copy=False)
    #
    #
    # @api.constrains('default_code')
    # def _check_default_code(self):
    #     for each in self:
    #         product_template_count = self.env['product.product'].search_count([('default_code', '=', each.default_code),('id','!=',each.id)])
    #         if product_template_count > 0:
    #             raise ValidationError('Exists ! Already a internal reference exists in this name')
    #

class FlarSubProductsTemplate(models.Model):
    _inherit = 'product.template'

    amount_python_compute = fields.Char()
    quantity_python_compute = fields.Text(string='Python Code',
        default='''
                    # Available variables:
                    #----------------------
                    # AP_FBD_PRODUCT_QTY: '[FBD] FLARE BURNER DIAMETER (INCHES)' object
                    # AP_FBL_PRODUCT_QTY: '[FBL] FLARE BURNER LENGTH (FEET)' object
                    # AP_AAD_PRODUCT_QTY: '[AAD] AIR ASSIST DIAMETER (INCHES)' object
                    # HP_FBD_PRODUCT_QTY: '[FBD] FLARE BURNER DIAMETER (INCHES)' object
                    # HP_FBL_PRODUCT_QTY: '[FBL] FLARE BURNER LENGTH (FEET)' object
                    # HP_AAD_PRODUCT_QTY: '[AAD] AIR ASSIST DIAMETER (INCHES)' object

                    # Note: returned value have to be set in the variable 'result'
result = ((AP_FBD_PRODUCT_QTY+14)/12)*3.1416*3*1.1''')

    amount_fix = fields.Float(string='Fixed Quantity',default=1.0)
    amount_select = fields.Selection([
        ('fix', 'Fixed Quantity'),
        ('code', 'Python Code'),
    ], string='Quantity Type', index=True, required=True, default='fix', help="The computation method for the rule amount.")

    sale_ok = fields.Boolean('Can be Sold', default=True, help='Product will be avaiable for Sale that is in sale order')
    purchase_ok = fields.Boolean('Can be Purchased', default=True, help='Product will be avaiable for purchase that is in purchase order')

    # @api.onchange('amount_select')
    def _compute_rule(self, localdict):
        self.ensure_one()
        if self.amount_select == 'fix':
            return self.amount_fix
        else:  # python code
            safe_eval(self.quantity_python_compute or 0.0, localdict, mode='exec', nocopy=True)
            return localdict['result']

