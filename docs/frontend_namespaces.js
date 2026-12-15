/**
 * Frontend application documentation hierarchy.
 *
 * This file defines the namespaces and shared data contracts used to group
 * the browser-side modules in the generated reference documentation.
 *
 * @file frontend_namespaces.js
 * @module frontend/overview
 */

/**
 * Browser-side application functionality.
 * @namespace Frontend
 */

/**
 * Shared browser-side services and helpers.
 * @namespace Frontend.Shared
 * @memberof Frontend
 */

/**
 * Authentication and account-management pages.
 * @namespace Frontend.Authentication
 * @memberof Frontend
 */

/**
 * Administrator pages and workflows.
 * @namespace Frontend.Admin
 * @memberof Frontend
 */

/**
 * Assigner pages and workflows.
 * @namespace Frontend.Assigner
 * @memberof Frontend
 */

/**
 * Reporter pages and workflows.
 * @namespace Frontend.Reporter
 * @memberof Frontend
 */

/**
 * Aid-provider team member pages and workflows.
 * @namespace Frontend.APTM
 * @memberof Frontend
 */

/**
 * Incident returned by the backend API.
 *
 * @typedef {Object} Incident
 * @property {number} id - Database identifier.
 * @property {string} incident_reference - Public incident reference.
 * @property {string} status - Current incident status.
 * @property {string} severity - Incident severity.
 * @property {string} description - Incident description.
 * @property {string} created_at - Creation timestamp.
 * @property {string} [updated_at] - Last update timestamp.
 * @property {string} [latitude] - Optional latitude value.
 * @property {string} [longitude] - Optional longitude value.
 */

/**
 * Incident note returned by the backend API.
 *
 * @typedef {Object} IncidentNote
 * @property {number} id - Note identifier.
 * @property {string} note - Note content.
 * @property {number} author_id - Author identifier.
 * @property {string} author_name - Display name of the author.
 * @property {string} author_role - Role of the author.
 * @property {string} created_at - Creation timestamp.
 */

/**
 * Realtime incident event delivered over the WebSocket connection.
 *
 * @typedef {Object} IncidentEvent
 * @property {string} event_id - Unique event identifier.
 * @property {string} event_type - Event type name.
 * @property {string} incident_reference - Related incident reference.
 * @property {Object} [payload] - Event-specific data.
 * @property {string} occurred_at - Event timestamp.
 */

/**
 * Notification rendered by the shared notification bell.
 *
 * @typedef {Object} IncidentNotification
 * @property {string} id - Notification identifier.
 * @property {string} title - Short notification title.
 * @property {string} message - Notification message.
 * @property {string} incidentReference - Related incident reference.
 * @property {string} occurredAt - Notification timestamp.
 * @property {string} eventType - Source event type.
 */
