export const metadata = {
  title: "Le Curateur Cadeaux",
  description: "Assistant d\'achat intelligent pour recommandations personalisees",
};

import "./globals.css";

export default function RootLayout({ children }) {
  return (
    <html lang="fr">
      <body>
        <header className="site-header">
          <div className="container">
            <h1>Le Curateur Cadeaux</h1>
            <p className="subtitle">Trouvez des idees en parlant naturellement.</p>
          </div>
        </header>
        <main className="container">{children}</main>
        <footer className="site-footer">
          <div className="container">
            <small>&copy; {new Date().getFullYear()} Gift Genie</small>
            <br />
            <small>
              En tant que Partenaire Amazon, nous realisons un benefice sur les achats eligibles.
            </small>
          </div>
        </footer>
      </body>
    </html>
  );
}
