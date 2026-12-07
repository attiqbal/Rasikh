import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Archivo_Black, IBM_Plex_Sans_Arabic, Inter } from "next/font/google";
import { SITE_DESCRIPTION, SITE_NAME, SITE_TAGLINE, SITE_URL } from "@/lib/site";
import { PwaSetup } from "@/components/pwa";
import { I18nProvider } from "@/components/i18n-provider";
import { dirFor, makeT } from "@/lib/i18n";
import { getLocale } from "@/lib/i18n-server";
import "./globals.css";

// Archivo Black for chunky display type, Inter for UI and body.
const archivoBlack = Archivo_Black({ weight: "400", subsets: ["latin"], variable: "--font-archivo-black", display: "swap" });
const inter = Inter({ subsets: ["latin"], variable: "--font-inter", display: "swap" });
// Arabic script (WS1). Inter has no Arabic letters, so the browser takes them from this font in
// every language, which also covers an Arabic item inside an English page.
const plexArabic = IBM_Plex_Sans_Arabic({
  weight: ["400", "500", "600", "700"], subsets: ["arabic"], variable: "--font-arabic", display: "swap",
});

// Defaults for every page; public pages set their own title, description and canonical link with
// pageMeta() (lib/site.ts). See docs/product/SEO.md.
export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: { default: `${SITE_NAME}: ${SITE_TAGLINE.toLowerCase()}`, template: `%s | ${SITE_NAME}` },
  description: SITE_DESCRIPTION,
  applicationName: SITE_NAME,
  openGraph: { type: "website", siteName: SITE_NAME, locale: "en_US" },
  twitter: { card: "summary_large_image" },
  // Allow full-size image previews and long snippets in results (and in AI answers' citations).
  robots: { index: true, follow: true, googleBot: { index: true, follow: true, "max-image-preview": "large", "max-snippet": -1, "max-video-preview": -1 } },
  formatDetection: { telephone: false },
  appleWebApp: { capable: true, title: SITE_NAME, statusBarStyle: "black" },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  // The app is dark-only (docs/product/DESIGN_SYSTEM.md section 4.1).
  colorScheme: "dark",
  themeColor: "#141414",
};

export default async function RootLayout({ children }: { children: ReactNode }) {
  const locale = await getLocale();
  const t = makeT(locale);
  return (
    <html lang={locale} dir={dirFor(locale)} className={`${archivoBlack.variable} ${inter.variable} ${plexArabic.variable}`}>
      <body className="min-h-dvh">
        {/* Keyboard and screen-reader users can jump past the header and menus (WCAG 2.4.1). */}
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:fixed focus:start-3 focus:top-3 focus:z-[100] focus:rounded-full focus:bg-primary focus:px-5 focus:py-3 focus:font-semibold focus:text-primary-foreground"
        >
          {t("common.skipToContent")}
        </a>
        <I18nProvider locale={locale}>{children}</I18nProvider>
        <PwaSetup />
      </body>
    </html>
  );
}
