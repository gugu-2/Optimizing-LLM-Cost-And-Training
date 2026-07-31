import type { Metadata } from "next";
import "./globals.css";
import Sidebar from "@/components/Sidebar";
import { ThemeProvider } from "@/components/ThemeContext";

export const metadata: Metadata = {
  title: "Cerberus | AI Gateway & Optimization Control Center",
  description: "Enterprise AI Security, SIMD Semantic Caching, and Compute Arbitrage Dashboard",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>
        <ThemeProvider>
          <div className="flex min-h-screen">
            {/* Persistent Left Sidebar */}
            <Sidebar />

            {/* Main Content Area offset for 64 (16rem / 256px) sidebar */}
            <main className="flex-1 ml-64 p-8 overflow-y-auto">
              {children}
            </main>
          </div>
        </ThemeProvider>
      </body>
    </html>
  );
}
