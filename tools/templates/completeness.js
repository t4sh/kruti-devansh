const report = JSON.parse(document.querySelector("#report-data").textContent);
const select = (selector) => document.querySelector(selector);

function formatCodepoints(values) {
  if (!values.length) return "—";

  return values
    .map((value) => {
      if (Number.isInteger(value)) {
        return `U+${value.toString(16).toUpperCase().padStart(4, "0")}`;
      }

      return value.split(" ")[0];
    })
    .join(", ");
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function gradeClass(grade) {
  return grade.toLowerCase().replaceAll(" ", "-");
}

function renderSummary() {
  const summary = report.summary;
  select("#meta").textContent =
    `${report.snapshot} · ${summary.fonts} fonts · ` +
    `Unicode ${report.method.unicode_data_version}`;
  select("#source").textContent = report.source;

  const metrics = [
    [summary.fonts, "font faces checked"],
    [summary.grade_counts.Complete, "complete at 100%"],
    [`${summary.average_score}%`, "average core coverage"],
    [summary.missing_control_mappings, "missing joiner mappings"],
  ];

  select("#summary").innerHTML = metrics
    .map(
      ([value, label]) =>
        `<div class="metric"><strong>${value}</strong>` +
        `<span>${label}</span></div>`,
    )
    .join("");

  select("#scope").textContent = report.method.scope;
  select("#scoring").textContent = report.method.scoring;
  select("#limits").textContent = report.method.limits;
  select("#grades").innerHTML = Object.entries(report.method.grades)
    .map(([label, range]) => `<li><strong>${label}</strong> · ${range}</li>`)
    .join("");
}

function renderFaces() {
  const query = select("#search").value.trim().toLocaleLowerCase();
  const selectedGrade = select("#grade-filter").value;
  const faces = report.faces.filter((face) => {
    const name = `${face.file} ${face.family} ${face.style}`.toLocaleLowerCase();
    return name.includes(query) && (!selectedGrade || face.grade === selectedGrade);
  });

  select("#count").textContent = `${faces.length} of ${report.summary.fonts} faces`;
  select("#faces").innerHTML = faces.map(renderFace).join("");
}

function renderFace(face) {
  return `
    <tr>
      <td class="face">
        ${escapeHtml(face.family)}
        <span class="style">${escapeHtml(face.style)}</span>
        <div class="code">${escapeHtml(face.file)}</div>
      </td>
      <td class="score">
        ${face.score}%
        <div class="bar"><i style="width:${face.score}%"></i></div>
      </td>
      <td><span class="badge ${gradeClass(face.grade)}">${escapeHtml(face.grade)}</span></td>
      <td class="score">
        ${face.extended_score}%
        <div class="bar"><i style="width:${face.extended_score}%"></i></div>
        <div class="code">${face.extended_covered}/${face.extended_required} code points</div>
      </td>
      <td class="code">${escapeHtml(formatCodepoints(face.missing_codepoints))}</td>
      <td class="code">${escapeHtml(formatCodepoints(face.blank_codepoints))}</td>
      <td class="code">${escapeHtml(formatCodepoints(face.missing_control_codepoints))}</td>
      <td class="code">${escapeHtml(formatCodepoints(face.supplemental_symbols_present))}</td>
    </tr>`;
}

select("#search").addEventListener("input", renderFaces);
select("#grade-filter").addEventListener("change", renderFaces);
renderSummary();
renderFaces();
