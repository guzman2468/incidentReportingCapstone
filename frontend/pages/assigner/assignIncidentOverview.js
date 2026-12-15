/**
 * Assigner incident details, resource assignment, and nearby-resource map.
 * @file assignIncidentOverview.js
 * @module frontend/assigner/assignIncidentOverview
 * @memberof Frontend.Assigner
 */

const params = new URLSearchParams(window.location.search);
const incidentReferenceMatch = /^INC-(\d{5})$/.exec(
  params.get("id")?.toUpperCase() || "",
);
const incidentNumber = incidentReferenceMatch
  ? Number(incidentReferenceMatch[1])
  : null;
const incidentId = Number.isInteger(incidentNumber)
  ? `INC-${String(incidentNumber).padStart(5, "0")}`
  : null;
let incidents = [];
const resourceHeatmapRadiusMiles = 25;
const resourceLoadZoneRadiusMiles = 0.5;
const activeWorkStatuses = new Set(["assigned", "in_progress"]);

const providerSelect = document.getElementById("providerSelect");
const teamSelect = document.getElementById("teamSelect");
const assignButton = document.getElementById("assignButton");
const providerSelectError = document.getElementById("providerSelectError");
const teamSelectError = document.getElementById("teamSelectError");
const assignmentMessage = document.getElementById("assignmentMessage");
const assignmentConfirmBackdrop = document.getElementById(
  "assignmentConfirmBackdrop",
);
const assignmentConfirmation = document.getElementById(
  "assignmentConfirmation",
);
const closeAssignmentConfirm = document.getElementById(
  "closeAssignmentConfirm",
);

function formatDisplayName(value) {
  return String(value ?? "")
    .trim()
    .toLowerCase()
    .replace(/(^|[\s'-])\w/g, (letter) => letter.toUpperCase());
}

function setProviderError(message) {
  providerSelect.classList.toggle("input-error", Boolean(message));
  providerSelectError.textContent = message || "";
}

function setTeamError(message) {
  teamSelect.classList.toggle("input-error", Boolean(message));
  teamSelectError.textContent = message || "";
}

// Match the admin overview: nearby incidents live below the left-side fields.
const nearbyCard = document.querySelector(".nearby-card");
const formFields = document.querySelector(".form-fields");
if (nearbyCard && formFields) {
  formFields.appendChild(nearbyCard);
}

let incident = null;
let incidentMap = null;
let mapMarkers = null;
let resourceHeatLayer = null;
const nearbyMarkers = new Map();

function escapeHTML(value) {
  return String(value ?? "").replace(
    /[&<>"']/g,
    (character) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      })[character],
  );
}

function getIncidentStatusLabel(status) {
  const statusKey = String(status ?? "").toLowerCase();
  return (
    {
      new: "NEW",
      assigned: "ASSIGNED",
      active: "IN PROGRESS",
      in_progress: "IN PROGRESS",
      resolved: "RESOLVED",
      closed: "CLOSED",
      cancelled: "CANCELLED",
    }[statusKey] || String(status ?? "UNKNOWN")
  ).toUpperCase();
}

function getIncidentStatusColors(status) {
  const statusKey = String(status ?? "").toLowerCase();
  return (
    {
      new: { background: "#fff4cc", border: "#ffad00" },
      assigned: { background: "#f1e6ff", border: "#9b4dff" },
      in_progress: { background: "#dff7ff", border: "#00aef3" },
      active: { background: "#dff7ff", border: "#00aef3" },
      resolved: { background: "#d9ffe9", border: "#00c853" },
      closed: { background: "#e2e8f0", border: "#64748b" },
      cancelled: { background: "#ffe2cc", border: "#c45a1c" },
    }[statusKey] || { background: "#e2e8f0", border: "#475569" }
  );
}

function formatDate(dateValue) {
  const date = new Date(dateValue);
  if (Number.isNaN(date.getTime())) return "date unavailable";

  const dateText = new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(date);
  const hours = date.getHours();
  const hour12 = hours % 12 || 12;
  const meridiem = hours >= 12 ? "PM" : "AM";
  const timeText = [hour12, date.getMinutes(), date.getSeconds()]
    .map((part) => String(part).padStart(2, "0"))
    .join(":");
  return `${dateText} ${timeText} ${meridiem}`;
}

function parseCoordinates(location) {
  const coordinatePattern = /^\s*(\d+(?:\.\d+)?)°\s*([NS])\s*,\s*(\d+(?:\.\d+)?)°\s*([EW])\s*$/i;
  const coordinateMatch = coordinatePattern.exec(String(location ?? ""));
  if (!coordinateMatch) return {};

  const latitude = Number(coordinateMatch[1]);
  const longitude = Number(coordinateMatch[3]);

  return {
    latitude: coordinateMatch[2].toUpperCase() === "S" ? -latitude : latitude,
    longitude:
      coordinateMatch[4].toUpperCase() === "W" ? -longitude : longitude,
  };
}

function normalizeIncident(rawIncident) {
  return {
    ...rawIncident,
    ...parseCoordinates(rawIncident.location),
    id: rawIncident.incident_reference,
    type: "Incident report",
    county: rawIncident.location,
    submitted: formatDate(rawIncident.created_at),
    status: String(rawIncident.status).toLowerCase(),
    resolvedDate: rawIncident.resolved_at
      ? formatDate(rawIncident.resolved_at)
      : "NOT RESOLVED",
    assignedProvider: rawIncident.assigned_provider_name || "",
    assignedTeam: rawIncident.assigned_team_name || "",
  };
}

async function loadNearbyIncidents() {
  const latitude = Number(incident?.latitude);
  const longitude = Number(incident?.longitude);
  const hasCoordinates =
    Number.isFinite(latitude) &&
    Number.isFinite(longitude) &&
    Math.abs(latitude) <= 90 &&
    Math.abs(longitude) <= 180;

  if (!hasCoordinates) {
    incidents = [];
    return;
  }

  const query = new URLSearchParams({
    latitude: String(latitude),
    longitude: String(longitude),
    radius_miles: String(resourceHeatmapRadiusMiles),
  });
  const response = await fetch(`/api/incidents/assigner/nearby?${query}`, {
    cache: "no-store",
  });
  if (!response.ok) throw new Error("Unable to load nearby incidents.");

  incidents = (await response.json())
    .map(normalizeIncident)
    .filter((candidate) => candidate.id !== incident.id);
}

// -------------------------------------
// Load and display the selected incident
// -------------------------------------

async function displayIncident() {
  const [response] = await Promise.all([
    fetch(
      `/api/incidents/assigner/${encodeURIComponent(incidentId || "")}`,
      { cache: "no-store" },
    ),
    loadAidProviders(),
  ]);
  if (!response.ok) throw new Error("Unable to load incident.");

  incident = normalizeIncident(await response.json());
  incidents = [];

  if (!incident) {
    document.querySelector(".overview-wrap").innerHTML = `
      <div class="incident-card">
        <h1>Incident not found</h1>
        <p class="hero-copy">
          This incident could not be found in the incident queue.
        </p>
        <a class="secondary-button" href="assignDashboard.html">
          Back to dashboard
        </a>
      </div>
    `;
    return;
  }

  document.getElementById("incidentNumber").textContent = incident.id;
  document.getElementById("incidentTitle").textContent = incident.title;

  const status = incident.status.toUpperCase();
  document.getElementById("submittedDate").textContent = formatDate(incident.created_at);
  document.getElementById("assignedAt").textContent = incident.assigned_at
    ? formatDate(incident.assigned_at)
    : "NOT ASSIGNED";
  document.getElementById("updatedAt").textContent = formatDate(incident.updated_at);
  document.getElementById("resolvedDate").textContent = incident.resolved_at
    ? formatDate(incident.resolved_at)
    : "NOT RESOLVED";
  document.getElementById("closedAt").textContent = status === "CLOSED"
    ? formatDate(incident.closed_at)
    : "NOT CLOSED";
  document.getElementById("cancelledAt").textContent = incident.cancelled_at || status === "CANCELLED"
    ? formatDate(incident.cancelled_at || incident.updated_at)
    : "NOT CANCELLED";
  document.getElementById("submittedDate").closest("span").hidden = false;
  document.getElementById("assignedAt").closest("span").hidden = false;
  document.getElementById("updatedAt").closest("span").hidden = false;
  document.getElementById("resolvedDate").closest("span").hidden = false;
  document.getElementById("closedAtField").hidden = false;
  document.getElementById("cancelledAtField").hidden = false;

  document.getElementById("incidentDescription").textContent =
    incident.description || "No description provided.";

  document.getElementById("incidentType").textContent =
    `Incident type: ${incident.type}`;

  document.getElementById("incidentCounty").textContent =
    `${incident.county} County`;

  const severity = incident.severity || "UNKNOWN";

  document.getElementById("severityValue").textContent = severity;
  document.getElementById("severityValue").className =
    `readonly-field severity-value severity-${String(severity).toLowerCase()}`;

  updateStatusBadge();
  updateAvailableProviders();
  await Promise.all([
    updateCurrentProvider(),
    loadNearbyIncidents().catch((error) => {
      console.error("Unable to load nearby incidents.", error);
      incidents = [];
    }),
  ]);
  updateNearbyIncidents();
}

function updateStatusBadge() {
  const badge = document.getElementById("statusBadge");

  const labels = {
    new: "NEW",
    assigned: "ASSIGNED",
    in_progress: "IN PROGRESS",
    active: "IN PROGRESS",
    resolved: "RESOLVED",
    closed: "CLOSED",
    cancelled: "CANCELLED",
  };

  badge.textContent = (labels[incident.status] || incident.status || "NEW").toUpperCase();
  badge.className = "status-badge";

  if (["resolved", "closed"].includes(incident.status)) {
    badge.classList.add(incident.status);
  } else if (incident.status === "active") {
    badge.classList.add("active");
  } else if (["new", "assigned"].includes(incident.status)) {
    badge.classList.add("new-status");
  }
}

let providers = [];
let availableTeams = [];
let providersLoaded = false;

async function loadAidProviders() {
  if (providersLoaded) return;

  providerSelect.replaceChildren(new Option("Loading aid providers...", ""));
  providerSelect.disabled = true;

  try {
    const response = await fetch("/api/aidProviders");
    if (!response.ok) throw new Error("Unable to load aid providers.");

    providers = await response.json();
    providersLoaded = true;
    updateAvailableProviders();
  } catch (error) {
    console.error(error);
    providerSelect.replaceChildren(
      new Option("Unable to load aid providers", ""),
    );
    setProviderError("Unable to load aid providers.");
  }
}

async function loadAidProviderTeams(providerId) {
  teamSelect.replaceChildren(new Option("Loading teams...", ""));
  teamSelect.disabled = true;
  availableTeams = [];

  if (!providerId) {
    teamSelect.replaceChildren(new Option("Select a team", ""));
    return;
  }

  if (!/^[0-9a-f-]{36}$/i.test(providerId)) {
    teamSelect.replaceChildren(new Option("Invalid aid provider", ""));
    setTeamError("The selected aid provider is invalid.");
    return;
  }

  try {
    const encodedProviderId = encodeURIComponent(providerId);
    const response = await fetch(
      `/api/aidProviders/${encodedProviderId}/teams`,
    );
    if (!response.ok) throw new Error("Unable to load aid provider teams.");

    availableTeams = await response.json();
    teamSelect.replaceChildren(new Option("Select a team", ""));
    availableTeams.forEach((team) => {
      const teamName = formatDisplayName(team.name);
      const teamDescription = String(team.description ?? "").trim();
      const teamLabel = teamDescription
        ? `${teamName}: ${teamDescription}`
        : teamName;
      teamSelect.add(new Option(teamLabel, team.id));
    });
    teamSelect.disabled = availableTeams.length === 0;

    if (!availableTeams.length) {
      teamSelect.replaceChildren(new Option("No teams found", ""));
    }
  } catch (error) {
    console.error(error);
    teamSelect.replaceChildren(new Option("Unable to load teams", ""));
    setTeamError("Unable to load aid provider teams.");
  }
}

function updateAvailableProviders() {
  providerSelect.replaceChildren(new Option("Select an aid provider", ""));
  providers.forEach((provider) => {
    const providerName = formatDisplayName(provider.name);
    const providerDescription = String(provider.description ?? "").trim();
    const providerLabel = providerDescription
      ? `${providerName}: ${providerDescription}`
      : providerName;
    providerSelect.add(new Option(providerLabel, provider.id));
  });
  providerSelect.disabled = !providers.length;
  setProviderError("");
}

async function updateCurrentProvider() {
  const provider = incident.assignedProvider || "";
  const assignedTeam = incident.assignedTeam || "";
  let currentProviderText = "NOT ASSIGNED";
  let assignmentSummaryText = "No provider has been assigned yet.";

  if (provider) {
    currentProviderText = provider;
    assignmentSummaryText = `Currently assigned to ${provider}`;
    assignmentSummaryText += assignedTeam ? ` · ${assignedTeam}` : "";
    assignmentSummaryText += ".";
  }

  document.getElementById("currentProvider").textContent = currentProviderText;
  const assignmentSummary = document.getElementById("assignmentSummary");
  if (assignmentSummary) assignmentSummary.textContent = assignmentSummaryText;

  const assignedProvider = providers.find(
    (availableProvider) =>
      availableProvider.name.toLowerCase() === provider.toLowerCase(),
  );
  providerSelect.value = assignedProvider?.id || "";
  await loadAidProviderTeams(providerSelect.value);
  const assignedTeamOption = availableTeams.find(
    (team) => team.name.toLowerCase() === assignedTeam.toLowerCase(),
  );
  teamSelect.value = assignedTeamOption?.id || "";

  const isPast = ["resolved", "closed"].includes(incident.status);
  const isCancelled = incident.status === "cancelled";
  const hasCompleteAssignment = providerSelect.value && teamSelect.value;
  const isAssigned = Boolean(provider && assignedTeam && hasCompleteAssignment);

  providerSelect.disabled = isCancelled || isPast || isAssigned || !providers.length;
  teamSelect.disabled = isCancelled || isPast || isAssigned || !availableTeams.length;
  assignButton.disabled = isCancelled || isPast || isAssigned || !hasCompleteAssignment;
  document.getElementById("noteInput").disabled = isCancelled;
  document.getElementById("addNoteButton").disabled = isCancelled;
  window.renderIncidentNotes(incident.notes);

  if (isCancelled) {
    assignButton.textContent = "Incident is CANCELLED";
  } else if (isPast) {
    assignButton.textContent = "Incident is CLOSED";
  } else {
    assignButton.textContent = "Assign to team";
  }
}

// -------------------------------------
// Map
// -------------------------------------

function buildResourceHeatmapPoints(latitude, longitude) {
  const activeIncidents = incidents
    .filter((candidate) => activeWorkStatuses.has(candidate.status))
    .map((candidate) => {
      const candidateLatitude = Number(candidate.latitude);
      const candidateLongitude = Number(candidate.longitude);
      const hasCoordinates =
        Number.isFinite(candidateLatitude) &&
        Number.isFinite(candidateLongitude) &&
        Math.abs(candidateLatitude) <= 90 &&
        Math.abs(candidateLongitude) <= 180;

      if (!hasCoordinates) return null;

      const distanceFromSelectedIncident = distanceInMiles(
        latitude,
        longitude,
        candidateLatitude,
        candidateLongitude,
      );

      return distanceFromSelectedIncident <= resourceHeatmapRadiusMiles
        ? { latitude: candidateLatitude, longitude: candidateLongitude }
        : null;
    })
    .filter(Boolean);

  const remainingIncidents = [...activeIncidents];
  const loadZones = [];

  while (remainingIncidents.length) {
    const seedIncident = remainingIncidents.shift();
    const zoneIncidents = [seedIncident];

    for (let index = remainingIncidents.length - 1; index >= 0; index -= 1) {
      const candidateIncident = remainingIncidents[index];
      const distance = distanceInMiles(
        seedIncident.latitude,
        seedIncident.longitude,
        candidateIncident.latitude,
        candidateIncident.longitude,
      );

      if (distance <= resourceLoadZoneRadiusMiles) {
        zoneIncidents.push(candidateIncident);
        remainingIncidents.splice(index, 1);
      }
    }

    loadZones.push({
      latitude:
        zoneIncidents.reduce((sum, item) => sum + item.latitude, 0) /
        zoneIncidents.length,
      longitude:
        zoneIncidents.reduce((sum, item) => sum + item.longitude, 0) /
        zoneIncidents.length,
      load: Math.min(zoneIncidents.length, 15),
    });
  }

  return loadZones;
}

function getResourceLoadColor(load) {
  if (load <= 3) return "#6d28d9";
  if (load <= 5) return "#1d4ed8";
  if (load <= 7) return "#15803d";
  if (load <= 9) return "#ca8a04";
  if (load <= 11) return "#c2410c";
  if (load <= 14) return "#b91c1c";
  return "#111111";
}

function updateResourceHeatLayer(latitude, longitude) {
  if (typeof L === "undefined") {
    return;
  }

  if (!resourceHeatLayer) {
    resourceHeatLayer = L.layerGroup().addTo(incidentMap);
  }

  resourceHeatLayer.clearLayers();
  buildResourceHeatmapPoints(latitude, longitude).forEach((zone) => {
    L.circle([zone.latitude, zone.longitude], {
      radius: resourceLoadZoneRadiusMiles * 1609.344,
      color: getResourceLoadColor(zone.load),
      opacity: 0,
      fillColor: getResourceLoadColor(zone.load),
      fillOpacity: zone.load >= 15 ? 0.3 : 0.42,
      interactive: false,
    }).addTo(resourceHeatLayer);
  });
}

function updateMap(nearby = []) {
  const mapElement = document.getElementById("incidentMap");
  const latitude = Number(incident.latitude);
  const longitude = Number(incident.longitude);

  const hasCoordinates =
    Number.isFinite(latitude) &&
    Number.isFinite(longitude) &&
    Math.abs(latitude) <= 90 &&
    Math.abs(longitude) <= 180;

  if (!hasCoordinates) {
    document.getElementById("incidentCoordinates").textContent =
      "Location unavailable";

    mapElement.textContent =
      "Map unavailable because this incident has no valid coordinates.";
    return;
  }

  const latitudeDirection = latitude >= 0 ? "N" : "S";
  const longitudeDirection = longitude >= 0 ? "E" : "W";

  document.getElementById("incidentCoordinates").textContent =
    `${Math.abs(latitude).toFixed(6)}° ${latitudeDirection}, ` +
    `${Math.abs(longitude).toFixed(6)}° ${longitudeDirection}`;

  if (typeof L === "undefined") {
    mapElement.textContent =
      "The interactive map could not load. Check your internet connection and reload the page.";
    return;
  }

  if (!incidentMap) {
    mapElement.textContent = "";
    incidentMap = L.map(mapElement).setView([latitude, longitude], 13);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      maxZoom: 19,
    }).addTo(incidentMap);
    mapMarkers = L.layerGroup().addTo(incidentMap);
  }

  mapMarkers.clearLayers();
  nearbyMarkers.clear();
  updateResourceHeatLayer(latitude, longitude);

  const selectedIncidentColors = getIncidentStatusColors(incident.status);

  const radiusMiles = Number(document.getElementById("radiusSelect").value);
  const radiusCircle = L.circle([latitude, longitude], {
    radius: radiusMiles * 1609.344,
    color: "#087f83",
    weight: 1,
    fillColor: "#087f83",
    fillOpacity: 0.08,
  }).addTo(mapMarkers);

  L.circleMarker([latitude, longitude], {
    radius: 10,
    color: "#ffffff",
    weight: 3,
    fillColor: selectedIncidentColors.border,
    fillOpacity: 1,
  })
    .bindPopup(
      `<strong>${escapeHTML(incident.id)} · ${escapeHTML(incident.title)} · ${escapeHTML(getIncidentStatusLabel(incident.status))}</strong><br>` +
        `${escapeHTML(incident.county)} County · Selected incident`,
    )
    .addTo(mapMarkers);

  nearby.forEach((other) => {
    const otherIncidentColors = getIncidentStatusColors(other.status);
    const nearbyMarker = L.circleMarker(
      [Number(other.latitude), Number(other.longitude)],
      {
      radius: 8,
      color: "#ffffff",
      weight: 3,
      fillColor: otherIncidentColors.border,
      fillOpacity: 1,
      },
    )
      .bindPopup(
        `<strong>${escapeHTML(other.id)} · ${escapeHTML(other.title)} · ${escapeHTML(getIncidentStatusLabel(other.status))}</strong><br>` +
          `${escapeHTML(other.location)}`,
      )
      .addTo(mapMarkers);

    nearbyMarkers.set(other.id, nearbyMarker);
  });

  incidentMap.fitBounds(radiusCircle.getBounds(), {
    padding: [16, 16],
    maxZoom: 14,
  });
  window.setTimeout(() => incidentMap.invalidateSize(), 0);
}

function focusNearbyIncident(incidentReference) {
  const marker = nearbyMarkers.get(incidentReference);
  if (!marker || !incidentMap) return;

  incidentMap.setView(marker.getLatLng(), Math.max(incidentMap.getZoom(), 13));
  marker.openPopup();
}

// -------------------------------------
// Nearby incidents
// -------------------------------------

// Calculate the straight-line distance between two coordinates in miles.
function distanceInMiles(lat1, lon1, lat2, lon2) {
  const earthRadius = 3958.8;
  const toRadians = (degrees) => (degrees * Math.PI) / 180;

  const dLat = toRadians(lat2 - lat1);
  const dLon = toRadians(lon2 - lon1);

  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRadians(lat1)) *
      Math.cos(toRadians(lat2)) *
      Math.sin(dLon / 2) ** 2;

  const safeA = Math.min(1, Math.max(0, a));

  return earthRadius * 2 * Math.atan2(Math.sqrt(safeA), Math.sqrt(1 - safeA));
}

function findNearbyIncidents(radius) {
  const latitude = Number(incident.latitude);
  const longitude = Number(incident.longitude);

  const hasCoordinates =
    Number.isFinite(latitude) &&
    Number.isFinite(longitude) &&
    Math.abs(latitude) <= 90 &&
    Math.abs(longitude) <= 180;

  if (!hasCoordinates) {
    return null;
  }

  return incidents
    .filter((other) => other.id !== incident.id)
    .map((other) => {
      const otherLat = Number(other.latitude);
      const otherLon = Number(other.longitude);

      if (
        !Number.isFinite(otherLat) ||
        !Number.isFinite(otherLon) ||
        Math.abs(otherLat) > 90 ||
        Math.abs(otherLon) > 180
      ) {
        return null;
      }

      return {
        ...other,
        distance: distanceInMiles(latitude, longitude, otherLat, otherLon),
      };
    })
    .filter((other) => other && other.distance <= radius)
    .sort((a, b) => a.distance - b.distance);
}

function updateNearbyIncidents() {
  const list = document.getElementById("nearbyList");
  const empty = document.getElementById("nearbyEmpty");
  const radius = Number(document.getElementById("radiusSelect").value);
  const nearby = findNearbyIncidents(radius);

  if (nearby === null) {
    list.innerHTML = "";
    empty.textContent =
      "Nearby incidents cannot be calculated because this incident has no valid coordinates.";
    empty.style.display = "block";
    updateMap();
    return;
  }

  list.innerHTML = nearby
    .map(
      (other) => `
    <button type="button" class="nearby-row" data-nearby-incident="${escapeHTML(other.id)}">
      <span class="nearby-info">
        <strong>${escapeHTML(other.title)}</strong>
        <small>
          ${escapeHTML(other.id)} · ${other.distance.toFixed(1)} miles away
        </small>
        <small>
          ${escapeHTML(other.status.toUpperCase())}
        </small>
      </span>
    </button>
  `,
    )
    .join("");

  empty.style.display = nearby.length ? "none" : "block";
  updateMap(nearby);
}

document
  .getElementById("radiusSelect")
  .addEventListener("change", updateNearbyIncidents);

document.getElementById("nearbyList").addEventListener("click", (event) => {
  const nearbyRow = event.target.closest("[data-nearby-incident]");
  if (!nearbyRow) return;

  focusNearbyIncident(nearbyRow.dataset.nearbyIncident);
});

providerSelect.addEventListener("change", async () => {
  setProviderError("");
  setTeamError("");
  teamSelect.value = "";
  await loadAidProviderTeams(providerSelect.value);
  const isPast = ["resolved", "closed"].includes(incident?.status);
  teamSelect.disabled = isPast || !availableTeams.length;
  assignButton.disabled =
    isPast || !providerSelect.value || !teamSelect.value;
});

teamSelect.addEventListener("change", () => {
  setTeamError("");
  const isPast = ["resolved", "closed"].includes(incident?.status);
  assignButton.disabled =
    isPast || !providerSelect.value || !teamSelect.value;
});

// -------------------------------------
// Provider assignment
// -------------------------------------

const assignmentConfirmDialog = document.getElementById("assignmentConfirmDialog");
const assignmentConfirmDialogBackdrop = document.getElementById(
  "assignmentConfirmDialogBackdrop",
);
const confirmAssignment = document.getElementById("confirmAssignment");
const cancelAssignmentConfirm = document.getElementById(
  "cancelAssignmentConfirm",
);
let pendingAssignment = null;

function closeAssignmentConfirmDialog() {
  if (assignmentConfirmDialog.open) assignmentConfirmDialog.close();
  assignmentConfirmDialogBackdrop.hidden = true;
  assignButton.focus();
}

cancelAssignmentConfirm.addEventListener(
  "click",
  () => {
    pendingAssignment = null;
    closeAssignmentConfirmDialog();
  },
);

assignmentConfirmDialog.addEventListener("close", () => {
  assignmentConfirmDialogBackdrop.hidden = true;
});

assignmentConfirmDialog.addEventListener("click", (event) => {
  const bounds = assignmentConfirmDialog.getBoundingClientRect();
  const clickedOutside =
    event.clientX < bounds.left ||
    event.clientX > bounds.right ||
    event.clientY < bounds.top ||
    event.clientY > bounds.bottom;

  if (clickedOutside) {
    pendingAssignment = null;
    closeAssignmentConfirmDialog();
  }
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && assignmentConfirmDialog.open) {
    pendingAssignment = null;
    closeAssignmentConfirmDialog();
  }
});

assignButton.addEventListener("click", () => {
  if (!incident || ["resolved", "closed"].includes(incident.status)) {
    return;
  }

  const selectedProvider = providers.find(
    (provider) => provider.id === providerSelect.value,
  );
  const selectedTeam = availableTeams.find(
    (team) => team.id === teamSelect.value,
  );

  if (!selectedProvider) {
    setProviderError("Please select an aid provider.");
    providerSelect.focus();
    return;
  }

  if (!selectedTeam) {
    setTeamError("Please select a team.");
    teamSelect.focus();
    return;
  }

  pendingAssignment = { selectedProvider, selectedTeam };
  document.getElementById("assignmentConfirmDialogText").textContent =
    `Are you sure you want to assign this incident to ` +
    `${formatDisplayName(selectedProvider.name)} — ` +
    `${formatDisplayName(selectedTeam.name)}?`;
  assignmentConfirmDialogBackdrop.hidden = false;
  assignmentConfirmDialog.showModal();
  cancelAssignmentConfirm.focus();
});

confirmAssignment.addEventListener("click", async () => {
  if (!pendingAssignment) return;

  const { selectedProvider, selectedTeam } = pendingAssignment;
  closeAssignmentConfirmDialog();

  try {
    assignButton.disabled = true;
    const response = await fetch("/api/incidents/assign", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        incident_reference: incident.incident_reference,
        aid_provider_id: selectedProvider.id,
        team_id: selectedTeam.id,
      }),
    });

    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.detail || "Unable to assign incident.");
    }

    incident.assignedProvider = selectedProvider.name;
    incident.assignedTeam = selectedTeam.name;
    incident.status = "assigned";
    updateStatusBadge();
    await updateCurrentProvider();

    assignmentConfirmation.textContent =
      `${formatDisplayName(selectedProvider.name)} — ` +
      `${formatDisplayName(selectedTeam.name)} will now receive this incident.`;
    assignmentConfirmBackdrop.hidden = false;
    assignmentConfirmBackdrop.showModal();
    closeAssignmentConfirm.focus();
  } catch (error) {
    console.error("Unable to assign incident.", error);
    assignmentMessage.textContent = error.message;
    assignmentMessage.hidden = false;
  } finally {
    assignButton.disabled = Boolean(incident?.assignedTeam);
  }
});

function closeAssignmentConfirmation() {
  if (assignmentConfirmBackdrop.open) assignmentConfirmBackdrop.close();
  assignmentConfirmBackdrop.hidden = true;
  assignButton.focus();
}

closeAssignmentConfirm.addEventListener("click", closeAssignmentConfirmation);
assignmentConfirmBackdrop.addEventListener("click", (event) => {
  if (event.target === assignmentConfirmBackdrop) closeAssignmentConfirmation();
});

// -------------------------------------
// Profile dropdown
// -------------------------------------

const userButton = document.getElementById("userButton");
const userDropdown = document.getElementById("userDropdown");

userButton.addEventListener("click", () => {
  const isOpen = userDropdown.classList.toggle("open");

  userButton.setAttribute("aria-expanded", String(isOpen));
  userDropdown.setAttribute("aria-hidden", String(!isOpen));
});

document.addEventListener("click", (event) => {
  if (!event.target.closest(".user-menu")) {
    userDropdown.classList.remove("open");
    userButton.setAttribute("aria-expanded", "false");
    userDropdown.setAttribute("aria-hidden", "true");
  }
});

document
  .getElementById("logoutButton")
  .addEventListener("click", window.logoutUser);

// Initialize the page.
if (!incidentId) {
  document.querySelector(".overview-wrap").innerHTML = `
    <div class="incident-card">
      <h1>No incident selected</h1>
      <p class="hero-copy">Choose an incident from the dashboard to view its details.</p>
      <a class="secondary-button" href="assignDashboard.html">
        Back to dashboard
      </a>
    </div>
  `;
} else {
  try {
    await displayIncident();
  } catch (error) {
    console.error(error);
    document.querySelector(".overview-wrap").innerHTML = `
      <div class="incident-card">
        <h1>Unable to load incident</h1>
        <p class="hero-copy">
          The incident details could not be loaded. Return to the dashboard and try again.
        </p>
        <a class="secondary-button" href="assignDashboard.html">
          Back to dashboard
        </a>
      </div>
    `;
  }
}

connectIncidentRealtime({
  onEvent: (event) => {
    window.notificationBell.recordEvent(event);
    if (event.incident_reference === incidentId) {
      if (event.event_type === "IncidentNoteAdded") {
        window.refreshIncidentNotes(incidentId).catch((error) =>
          console.error(error),
        );
      } else {
        displayIncident().catch((error) => console.error(error));
      }
    }
  },
  onReconnect: () => {
    if (incidentId) displayIncident().catch((error) => console.error(error));
  },
});
