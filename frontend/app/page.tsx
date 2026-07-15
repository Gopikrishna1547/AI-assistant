const foundations = [
  "Versioned and validated API foundation",
  "Secure environment configuration",
  "Automated backend and frontend checks",
  "Containerized local development foundation",
];

export default function Home() {
  return (
    <main>
      <section className="hero" aria-labelledby="page-title">
        <p className="eyebrow">Project scaffold · Phase 1</p>
        <h1 id="page-title">Advanced AI Excel Expert Assistant</h1>
        <p className="summary">
          Engineering foundations are ready. Formula assistance, workbook analysis, and AI
          retrieval are intentionally reserved for reviewed future phases.
        </p>
        <ul>
          {foundations.map((foundation) => (
            <li key={foundation}>{foundation}</li>
          ))}
        </ul>
        <p className="safety">
          This scaffold does not accept files or execute formulas, macros, or workbook links.
        </p>
      </section>
    </main>
  );
}
