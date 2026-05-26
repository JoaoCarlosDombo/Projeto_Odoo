import io
import base64
from lxml import etree
from odoo import models, fields, api

class SaftExportWizard(models.TransientModel):
    _name = 'saft.export.wizard'
    _description = 'Exportador SAF-T Angola'

    date_from = fields.Date(string="Data Inicial", required=True)
    date_to = fields.Date(string="Data Final", required=True)
    company_id = fields.Many2one('res.company', string='Empresa', default=lambda self: self.env.company)
    
    file_data = fields.Binary(string="Ficheiro SAF-T (AO)", readonly=True)
    file_name = fields.Char(string="Nome do Ficheiro", readonly=True)

    def action_export(self):
        # Inicializa o nó raiz do XML SAF-T
        root = etree.Element("AuditFile", xmlns="urn:OECD:StandardAuditFile-Tax:AO_1.01_01")
        
        # 1. Elemento Header
        header = etree.SubElement(root, "Header")
        etree.SubElement(header, "AuditFileSchemaVersion").text = "1.01_01"
        etree.SubElement(header, "CompanyID").text = self.company_id.vat or "999999999"
        etree.SubElement(header, "TaxRegistrationNumber").text = self.company_id.vat or "999999999"
        etree.SubElement(header, "CompanyName").text = self.company_id.name
        etree.SubElement(header, "SoftwareValidationNumber").text = self.company_id.agt_software_number or "000/AGT/2026"
        etree.SubElement(header, "ProductVersion").text = "18.0"
        etree.SubElement(header, "ProductName").text = "Odoo Custom AO"

        # 2. Elemento SourceDocuments (Faturas)
        source_docs = etree.SubElement(root, "SourceDocuments")
        sales_invoices = etree.SubElement(source_docs, "SalesInvoices")
        
        invoices = self.env['account.move'].search([
            ('move_type', 'in', ['out_invoice', 'out_refund']),
            ('state', '=', 'posted'),
            ('invoice_date', '>=', self.date_from),
            ('invoice_date', '<=', self.date_to),
            ('company_id', '=', self.company_id.id)
        ])
        
        total_debit = 0.0
        total_credit = 0.0
        
        for inv in invoices:
            invoice_node = etree.SubElement(sales_invoices, "Invoice")
            etree.SubElement(invoice_node, "InvoiceNo").text = inv.name
            etree.SubElement(invoice_node, "InvoiceDate").text = inv.invoice_date.strftime('%Y-%m-%d')
            etree.SubElement(invoice_node, "InvoiceType").text = "FT" if inv.move_type == 'out_invoice' else "NC"
            
            # Dados de Criptografia da AGT
            etree.SubElement(invoice_node, "Hash").text = inv.agt_hash or ""
            etree.SubElement(invoice_node, "HashControl").text = inv.agt_hash_control or ""
            
            # Entidades de valor
            document_totals = etree.SubElement(invoice_node, "DocumentTotals")
            etree.SubElement(document_totals, "TaxPayable").text = "{:.2f}".format(inv.amount_tax)
            etree.SubElement(document_totals, "NetTotal").text = "{:.2f}".format(inv.amount_untaxed)
            etree.SubElement(document_totals, "GrossTotal").text = "{:.2f}".format(inv.amount_total)
            
            if inv.move_type == 'out_invoice':
                total_credit += inv.amount_untaxed
            else:
                total_debit += inv.amount_untaxed

        etree.SubElement(sales_invoices, "NumberOfEntries").text = str(len(invoices))
        etree.SubElement(sales_invoices, "TotalDebit").text = "{:.2f}".format(total_debit)
        etree.SubElement(sales_invoices, "TotalCredit").text = "{:.2f}".format(total_credit)

        # Transformar árvore em bytes UTF-8
        xml_string = etree.tostring(root, pretty_print=True, xml_declaration=True, encoding="utf-8")
        
        self.write({
            'file_data': base64.b64encode(xml_string),
            'file_name': f"SAFT_AO_{self.date_from}_{self.date_to}.xml"
        })
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'saft.export.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }
