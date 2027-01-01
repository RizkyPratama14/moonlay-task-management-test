import "./globals.css";

export const metadata = {
  title: "Moonlay Task Management",
  description: "Simple Task Management App with FastAPI, PostgreSQL, and AI Chatbot",
};

export default function RootLayout({ children }) {
  return (
    <html lang="id">
      <body>{children}</body>
    </html>
  );
}
