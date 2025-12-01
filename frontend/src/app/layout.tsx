import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { ClerkProvider } from "@clerk/nextjs";
import "./globals.css";
import { SiteHeader } from "@/components/site-header";
import { SiteFooter } from "@/components/site-footer";
import { SearchProvider } from "@/contexts/search-context";
import { ProfileProvider } from "@/contexts/profile-context";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

export const metadata: Metadata = {
  title: "Baltimore Buzz - Discover Amazing Events",
  description: "Find and discover amazing events happening in Baltimore. Music, arts, volunteering, tech, and more.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <ClerkProvider>
      <html lang="en">
        <body className={`${inter.variable} antialiased`} suppressHydrationWarning={true}>
          <ProfileProvider>
            <SearchProvider>
              <div className="min-h-screen bg-[var(--bg)]">
                <SiteHeader />
                <main className="flex-1">
                  {children}
                </main>
                <SiteFooter />
              </div>
            </SearchProvider>
          </ProfileProvider>
        </body>
      </html>
    </ClerkProvider>
  );
}
