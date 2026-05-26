from odoo import models, fields

class ResCompany(models.Model):
    _inherit = 'res.company'

    agt_software_number = fields.Char(string="Número de Validação do Software", help="Número atribuído pela AGT")
    agt_private_key = fields.Text(string="Chave Privada RSA (Formato PEM)", help="Usada para assinar digitalmente os documentos.")
    agt_public_key = fields.Text(string="Chave Pública RSA", help="Exportada no SAF-T.")
