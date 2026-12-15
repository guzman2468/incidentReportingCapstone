const fs = require("fs");
const path = require("path");

const outputDirectory = path.resolve(__dirname, "frontend");

const moduleOrder = [
  "frontend/overview",
  "frontend/shared/",
  "frontend/reporter/",
  "frontend/assigner/",
  "frontend/aptm/",
  "frontend/authentication/",
  "frontend/admin/",
];

const namespaceOrder = [
  "Frontend",
  "Shared",
  "Reporter",
  "Assigner",
  "APTM",
  "Authentication",
  "Admin",
];

function getNavigationLabel(listItem) {
  return listItem
    .replace(/<[^>]+>/g, "")
    .replace(/&amp;/g, "&")
    .trim();
}

function sortNavigationItems(listMarkup, preferredOrder) {
  const listItems = listMarkup.match(/<li>[\s\S]*?<\/li>/g) || [];

  listItems.sort((leftItem, rightItem) => {
    const leftLabel = getNavigationLabel(leftItem);
    const rightLabel = getNavigationLabel(rightItem);
    const leftIndex = preferredOrder.findIndex((value) =>
      leftLabel.startsWith(value),
    );
    const rightIndex = preferredOrder.findIndex((value) =>
      rightLabel.startsWith(value),
    );

    return (leftIndex === -1 ? preferredOrder.length : leftIndex) -
      (rightIndex === -1 ? preferredOrder.length : rightIndex) ||
      leftLabel.localeCompare(rightLabel);
  });

  return listItems.join("");
}

function reorderSection(html, sectionName, preferredOrder) {
  const sectionPattern = new RegExp(
    `(<h3>${sectionName}<\\/h3><ul>)([\\s\\S]*?)(<\\/ul>)`,
  );

  return html.replace(sectionPattern, (match, opening, listMarkup, closing) =>
    opening + sortNavigationItems(listMarkup, preferredOrder) + closing,
  );
}

for (const fileName of fs.readdirSync(outputDirectory)) {
  if (!fileName.endsWith(".html")) continue;

  const filePath = path.join(outputDirectory, fileName);
  let html = fs.readFileSync(filePath, "utf8");
  html = reorderSection(html, "Modules", moduleOrder);
  html = reorderSection(html, "Namespaces", namespaceOrder);
  fs.writeFileSync(filePath, html);
}
