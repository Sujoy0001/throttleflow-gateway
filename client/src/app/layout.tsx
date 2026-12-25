import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ThrottleFlow | Gateway Dashboard",
  description: "Monitor API traffic and manage your ThrottleFlow gateway.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
