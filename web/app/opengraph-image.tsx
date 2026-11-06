import { ImageResponse } from "next/og";
import { SITE_NAME, SITE_TAGLINE } from "@/lib/site";

// The share card for every public page (link previews in chats and social apps). Poster look:
// dark canvas, one lime keyword. Built at build time with the bundled font, so nothing is fetched.
export const alt = `${SITE_NAME}: ${SITE_TAGLINE.toLowerCase()}. Practice tests, mock exams, lessons and a tutor.`;
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpenGraphImage() {
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "space-between", background: "#141414", color: "#fdf9f0", padding: 72 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 20, fontSize: 40, fontWeight: 800, letterSpacing: -1 }}>
          {/* The logo mark: a cream tile, three answer bars, a lime dot (components/logo.tsx). */}
          <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", width: 72, height: 72, borderRadius: 20, background: "#fdf9f0", padding: 18 }}>
            <div style={{ display: "flex", height: 9, borderRadius: 5, background: "#141414" }} />
            <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <div style={{ display: "flex", width: 22, height: 9, borderRadius: 5, background: "#141414" }} />
              <div style={{ display: "flex", width: 12, height: 12, borderRadius: 6, background: "#c7ff69", border: "2px solid #141414" }} />
            </div>
            <div style={{ display: "flex", height: 9, borderRadius: 5, background: "#141414" }} />
          </div>
          EXAMUTOR
        </div>
        <div style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ display: "flex", fontSize: 96, letterSpacing: -2, lineHeight: 1 }}>
            TEST. LEARN.&nbsp;<span style={{ color: "#C7FF69" }}>IMPROVE.</span>
          </div>
          <div style={{ display: "flex", marginTop: 28, fontSize: 36, color: "#cfcac0" }}>
            Online testing and tuition: practice tests, mock exams, lessons, videos and a tutor.
          </div>
        </div>
        <div style={{ display: "flex", fontSize: 26, color: "#A3A3A3" }}>First course: the Digital SAT · examutor.com</div>
      </div>
    ),
    size,
  );
}
