from odoo import models, fields

class AccountTax(models.Model):
    _inherit = 'account.tax'

    agt_tax_type = fields.Selection([
        ('IVA', 'IVA'),
        ('IS', 'Imposto do Selo'),
        ('NS', 'Não Sujeito')
    ], string="Tipo de Imposto AGT", default='IVA')
    
    agt_tax_code = fields.Selection([
        ('NOR', 'Taxa Normal'),
        ('INT', 'Taxa Intermédia'),
        ('RED', 'Taxa Reduzida'),
        ('ISE', 'Isento'),
        ('OUT', 'Outros')
    ], string="Código de Imposto AGT", default='NOR')

    agt_exemption_reason_code = fields.Char(
        string="Código do Motivo de Isenção", 
        help="Ex: M10, M11, M15. Obrigatório se o imposto for Isento."
    )
