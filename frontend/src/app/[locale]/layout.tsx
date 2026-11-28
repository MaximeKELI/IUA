import type { Metadata, Viewport } from "next";
import { NextIntlClientProvider } from "next-intl";
import { getMessages, getTranslations, setRequestLocale } from "next-intl/server";
import { notFound } from "next/navigation";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { PwaRegister } from "@/components/PwaRegister";
import { WhatsAppFloat } from "@/components/intl/WhatsAppFloat";
import { buildLocaleAlternates } from "@/lib/intl/seo";
import { locales, rtlLocales, type AppLocale, routing } from "@/i18n/routing";

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#0A2342",
};

export function generateStaticParams() {
  return locales.map((locale) => ({ locale }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "meta" });
  return {
    title: {
      default: t("siteName"),
      template: `%s · ${t("siteName")}`,
    },
    description: t("defaultDescription"),
    alternates: buildLocaleAlternates("/"),
    metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000"),
    manifest: "/manifest.webmanifest",
    appleWebApp: {
      capable: true,
      title: t("siteName"),
      statusBarStyle: "default",
    },
  };
}

export default async function LocaleLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  if (!routing.locales.includes(locale as AppLocale)) notFound();

  setRequestLocale(locale);
  const messages = await getMessages();
  const dir = rtlLocales.includes(locale as AppLocale) ? "rtl" : "ltr";

  return (
    <html lang={locale} dir={dir}>
      <head>
        <link rel="preload" href="/brand/campus-hero.png" as="image" type="image/png" />
        <link rel="preload" href="/brand/logo-iua-white-v2.svg" as="image" type="image/svg+xml" />
      </head>
      <body className="font-sans antialiased">
        <NextIntlClientProvider locale={locale} messages={messages} timeZone="Africa/Abidjan">
          <ErrorBoundary>
            {children}
            <WhatsAppFloat />
            <PwaRegister />
          </ErrorBoundary>
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
