import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SmartQuoter",
  description: "Asistente de cotizaciones SmartQuoter",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}
