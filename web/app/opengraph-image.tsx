import { ImageResponse } from "next/og";
import { SITE_NAME, SITE_TAGLINE } from "@/lib/site";

// The share card for every public page (link previews in chats and social apps). Poster look:
// dark canvas, one lime keyword. Built at build time with the bundled font, so nothing is fetched.
export const alt = `${SITE_NAME}: ${SITE_TAGLINE.toLowerCase()}.`;
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpenGraphImage() {
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "space-between", background: "#141414", color: "#fdf9f0", padding: 72 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 20, fontSize: 40, fontWeight: 800, letterSpacing: -1 }}>
          {/* The logo mark: a cream tile, three bars widening to the ground, a lime dot (components/logo.tsx). */}
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "space-between", width: 72, height: 72, borderRadius: 20, background: "#fdf9f0", padding: "12px 0 12px" }}>
            <div style={{ display: "flex", width: 14, height: 14, borderRadius: 7, background: "#c7ff69", border: "2px solid #141414" }} />
            <div style={{ display: "flex", width: 16, height: 8, borderRadius: 4, background: "#141414" }} />
            <div style={{ display: "flex", width: 29, height: 8, borderRadius: 4, background: "#141414" }} />
            <div style={{ display: "flex", width: 42, height: 8, borderRadius: 4, background: "#141414" }} />
          </div>
          RASIKH
        </div>
        <div style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ display: "flex", fontSize: 76, letterSpacing: -2, lineHeight: 1 }}>
            LEARNING THAT&nbsp;<span style={{ color: "#C7FF69" }}>TAKES ROOT.</span>
          </div>
          <div style={{ display: "flex", marginTop: 28, fontSize: 36, color: "#cfcac0" }}>
            Lessons, practice, supervised checks and clear reports, in Arabic and English.
          </div>
        </div>
        <div style={{ display: "flex", fontSize: 26, color: "#A3A3A3" }}>For schools in Qatar</div>
      </div>
    ),
    size,
  );
}
