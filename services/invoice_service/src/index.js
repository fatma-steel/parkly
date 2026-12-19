const express = require("express");
const soap = require("soap");
const fs = require("fs");
const path = require("path");

const app = express();
const PORT = process.env.PORT || 8009;
const wsdl = fs.readFileSync(path.join(__dirname, "..", "wsdl", "invoice.wsdl"), "utf8");

const VAT_RATE = 0.20;
let counter = 1000;

const service = {
  InvoiceService: {
    InvoicePort: {
      CreateInvoice(args) {
        const amount = Number(args.amount);
        if (!args.plate || !(amount >= 0)) {
          throw { Fault: { faultcode: "soap:Client", faultstring: "Plaka ve geçerli tutar gerekli" } };
        }
        const vat = Math.round(amount * VAT_RATE * 100) / 100;
        counter += 1;
        return {
          invoice_no: "INV-" + counter,
          net_amount: amount,
          vat: vat,
          gross_amount: amount + vat,
          issued_at: new Date().toISOString(),
        };
      },
    },
  },
};

app.get("/health", (req, res) => {
  res.json({ status: "ok", service: "invoice-service" });
});

app.listen(PORT, () => {
  soap.listen(app, "/wsdl", service, wsdl);
  console.log(`invoice-service SOAP ${PORT} portunda`);
});