const express = require("express");

const app = express();
const PORT = process.env.PORT || 8008;
const grpc = require("@grpc/grpc-js");
const protoLoader = require("@grpc/proto-loader");
const path = require("path");

const packageDef = protoLoader.loadSync(path.join(__dirname, "..", "proto", "pricing.proto"), { keepCase: true, defaults: true});
const pricingProto = grpc.loadPackageDefinition(packageDef).pricing;
const pricingClient = new pricingProto.PricingService(process.env.PRICING_ADDR || "pricing:50051", grpc.credentials.createInsecure());

const soap = require("soap");
const INVOICE_WSDL = process.env.INVOICE_WSDL || "http://invoice:8009/wsdl?wsdl";


app.get("/health", (req, res) => {
    res.json({ status: "ok", service: "finder-service"});
});

app.get("/api/v1/finder/geocode", async (req, res) => {
    const address = req.query.address;
    if (!address) {
        return res.status(400).json({ error: "address parametresi gerekli" });
    }

    const url = "https://nominatim.openstreetmap.org/search?format=json&limit=1&q=" + encodeURIComponent(address);

    try {
        const response = await fetch(url, {
            headers: { "User-Agent": "parking-ev-student-project/1.0"},
        });
        const results = await response.json();

        if(results.length === 0) {
            return res.status(404).json({ error: "Adres bulunamadı"});
        }

        const place = results[0];
        res.json({
            address: address,
            display_name: place.display_name,
            lat: Number(place.lat),
            lon: Number(place.lon),

source: "OpenStreetMap Nominatim",
});
    }   catch (error) {
        res.status(502).json({ error: "Harita servisine ulaşılamadı"});
    }
});

app.get("/api/v1/finder/price", (req, res) => {
const request = {
minutes: Number(req.query.minutes || 0),
is_ev: req.query.is_ev === "true",
kwh: Number(req.query.kwh || 0),
};
pricingClient.CalculateFee(request, (err, replay) => {
if( err && err.code === grpc.status.INVALID_ARGUMENT) {
return res.status(400).json({ error: err.details });
}
if(err) {
return res.status(502).json({ error: "Ücret servisine ulaşılamadı"});
}
res.json({ ...replay, via: "gRPC" });
});
});

app.get("/api/v1/finder/invoice", (req, res) => {
    const plate = req.query.plate;
    if (!plate) {
        return res.status(400).json({ error: "plate parametresi gerekli" });
    }
    const request = {
        minutes: Number(req.query.minutes || 0),
        is_ev: req.query.is_ev === "true",
        kwh: Number(req.query.kwh || 0),
    };
    pricingClient.CalculateFee(request, async (err, fee) => {
        if (err) {
            return res.status(502).json({ error: "Ücret servisine ulaşılamadı" });
        }
        try {
            const client = await soap.createClientAsync(INVOICE_WSDL);
            const [invoice] = await client.CreateInvoiceAsync({ plate: plate, amount: fee.total });
            res.json({ fee: fee, invoice: invoice, via: "REST -> gRPC -> SOAP" });
        } catch (error) {
            res.status(502).json({ error: "Fatura servisine ulaşılamadı" });
        }
    });
});

app.listen(PORT, () => {
    console.log(`finder-service ${PORT} portunda çalışıyor`);
});