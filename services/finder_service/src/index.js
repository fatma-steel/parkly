const express = require("express");

const app = express();
const PORT = process.env.PORT || 8008;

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


app.listen(PORT, () => {
    console.log(`finder-service ${PORT} portunda çalışıyor`);
});