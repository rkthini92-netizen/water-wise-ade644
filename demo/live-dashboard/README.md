# Water Wise live dashboard

Reads the public ThingSpeak channel 3621155 (GroupK Water Wise) every 15 seconds.
Built with React, shadcn/ui, ECharts and anime.js.

- Open `../water_wise_live_dashboard.html` to use it. It needs internet, but no server and no API key.
- Add `?channel=ID` to the address to show another public channel with the same eight fields.
- To change it: `npm install`, `npm run dev`, then `npm run build` and copy `dist/index.html` over the file above.
