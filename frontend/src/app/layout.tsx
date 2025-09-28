import type { Metadata } from "next";
import { Inter, Fredoka } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });
const fredoka = Fredoka({ subsets: ["latin"], variable: "--font-fredoka" });

export const metadata: Metadata = {
  title: "CharmCity Events",
  description: "Discover amazing events in Baltimore",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${inter.variable} ${fredoka.variable}`}>
      <body className="min-h-screen bg-[radial-gradient(1200px_800px_at_10%_-10%,theme(colors.brand.100),transparent),radial-gradient(1000px_600px_at_90%_10%,theme(colors.sky.100),transparent)] text-neutral-900 antialiased">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">{children}</div>
      </body>
    </html>
  );
}