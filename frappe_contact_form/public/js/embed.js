(function () {
  "use strict";

  var PUBLIC_SETTINGS_ENDPOINT = "/api/method/frappe_contact_form.api.get_public_settings";
  var SUBMIT_ENDPOINT = "/api/method/frappe_contact_form.api.submit";
  var CSS_PATH = "/assets/frappe_contact_form/css/contact_form.css";

  var CSS_ID = "frappe-contact-form-css";
  var TURNSTILE_SCRIPT_ID = "frappe-contact-form-turnstile-script";
  var RECAPTCHA_V2_SCRIPT_ID = "frappe-contact-form-recaptcha-v2-script";
  var RECAPTCHA_V3_SCRIPT_ID = "frappe-contact-form-recaptcha-v3-script";

  var PROVIDER_NONE = "None";
  var PROVIDER_TURNSTILE = "Cloudflare Turnstile";
  var PROVIDER_RECAPTCHA_V2 = "Google reCAPTCHA v2";
  var PROVIDER_RECAPTCHA_V3 = "Google reCAPTCHA v3";

  var localeTexts = {
    en: {
      unavailable: "Contact form is currently unavailable.",
      name: "Name",
      email: "Email",
      phone: "Phone",
      subject: "Subject",
      message: "Message",
      send: "Send message",
      sending: "Sending...",
      successFallback: "Thank you. Your message has been sent.",
      errorFallback: "Sorry, we could not send your message. Please try again later.",
      networkError: "Network error. Please try again later.",
      captchaError: "CAPTCHA verification is not ready. Please try again.",
      consentFallback:
        "I agree that my submitted data may be processed for the purpose of responding to my enquiry, in accordance with the Privacy Policy."
    },
    lt: {
      unavailable: "Kontaktų forma šiuo metu nepasiekiama.",
      name: "Vardas",
      email: "El. paštas",
      phone: "Telefonas",
      subject: "Tema",
      message: "Žinutė",
      send: "Siųsti žinutę",
      sending: "Siunčiama...",
      successFallback: "Ačiū. Jūsų žinutė išsiųsta.",
      errorFallback: "Atsiprašome, žinutės išsiųsti nepavyko. Bandykite dar kartą vėliau.",
      networkError: "Ryšio klaida. Bandykite dar kartą vėliau.",
      captchaError: "CAPTCHA patikra dar neparuošta. Bandykite dar kartą.",
      consentFallback:
        "Sutinku, kad mano pateikti duomenys būtų tvarkomi atsakymo į užklausą tikslu pagal Privatumo politiką."
    }
  };

  function getDocumentLocale(container) {
    var explicitLocale = (container.getAttribute("data-fcf-locale") || "").toLowerCase().trim();

    if (explicitLocale) {
      return explicitLocale.indexOf("lt") === 0 ? "lt" : "en";
    }

    var htmlLang = (document.documentElement.getAttribute("lang") || "").toLowerCase().trim();

    if (htmlLang.indexOf("lt") === 0) {
      return "lt";
    }

    return "en";
  }

  function getTexts(container) {
    var locale = getDocumentLocale(container);
    return localeTexts[locale] || localeTexts.en;
  }

  function getCaptchaProvider(settings) {
    var provider = (settings && settings.captcha_provider) || "";

    if (!provider && settings && settings.turnstile_enabled) {
      provider = PROVIDER_TURNSTILE;
    }

    return provider || PROVIDER_NONE;
  }

  function escapeHtml(value) {
    return String(value || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  function injectCssOnce() {
    if (document.getElementById(CSS_ID)) {
      return;
    }

    var link = document.createElement("link");
    link.id = CSS_ID;
    link.rel = "stylesheet";
    link.href = CSS_PATH;
    document.head.appendChild(link);
  }

  function getCsrfToken() {
    if (window.frappe && window.frappe.csrf_token) {
      return window.frappe.csrf_token;
    }

    var meta = document.querySelector('meta[name="csrf-token"]');
    if (meta && meta.getAttribute("content")) {
      return meta.getAttribute("content");
    }

    var cookieMatch = document.cookie.match(/(?:^|;\s*)csrf_token=([^;]+)/);
    if (cookieMatch && cookieMatch[1]) {
      return decodeURIComponent(cookieMatch[1]);
    }

    return "";
  }

  function appendDefaultHeaders(url, options) {
    options = options || {};
    var headers = new Headers(options.headers || {});

    if (!headers.has("Accept")) {
      headers.set("Accept", "application/json");
    }

    if (options.method && options.method.toUpperCase() !== "GET" && url.indexOf("/api/method/") !== -1) {
      var csrfToken = getCsrfToken();
      if (csrfToken && !headers.has("X-Frappe-CSRF-Token")) {
        headers.set("X-Frappe-CSRF-Token", csrfToken);
      }
    }

    return Object.assign({}, options, {
      headers: headers,
      credentials: "same-origin"
    });
  }

  function fetchJson(url, options) {
    return fetch(url, appendDefaultHeaders(url, options || {}))
      .then(function (response) {
        return response
          .json()
          .catch(function () {
            return {};
          })
          .then(function (payload) {
            var data = payload && payload.message ? payload.message : payload;
            data.__http_status = response.status;
            data.__response_ok = response.ok;
            return data;
          });
      });
  }

  function loadScriptOnce(id, src) {
    return new Promise(function (resolve, reject) {
      if (document.getElementById(id)) {
        var existing = document.getElementById(id);

        if (existing.getAttribute("data-loaded") === "1") {
          resolve();
          return;
        }

        existing.addEventListener("load", function () {
          resolve();
        });
        existing.addEventListener("error", function () {
          reject(new Error("Script failed to load: " + src));
        });
        return;
      }

      var script = document.createElement("script");
      script.id = id;
      script.src = src;
      script.async = true;
      script.defer = true;

      script.onload = function () {
        script.setAttribute("data-loaded", "1");
        resolve();
      };

      script.onerror = function () {
        reject(new Error("Script failed to load: " + src));
      };

      document.head.appendChild(script);
    });
  }

  function loadTurnstileScript() {
    if (window.turnstile) {
      return Promise.resolve();
    }

    return loadScriptOnce(
      TURNSTILE_SCRIPT_ID,
      "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit"
    );
  }

  function loadRecaptchaV2Script() {
    if (window.grecaptcha && window.grecaptcha.render) {
      return Promise.resolve();
    }

    return loadScriptOnce(
      RECAPTCHA_V2_SCRIPT_ID,
      "https://www.google.com/recaptcha/api.js?render=explicit"
    );
  }

  function loadRecaptchaV3Script(siteKey) {
    if (window.grecaptcha && window.grecaptcha.execute) {
      return Promise.resolve();
    }

    return loadScriptOnce(
      RECAPTCHA_V3_SCRIPT_ID,
      "https://www.google.com/recaptcha/api.js?render=" + encodeURIComponent(siteKey)
    );
  }

  function setMessage(form, type, text) {
    var messageBox = form.querySelector(".fcf-message");

    if (!messageBox) {
      return;
    }

    messageBox.className = "fcf-message";

    if (type === "success") {
      messageBox.classList.add("fcf-success");
    }

    if (type === "error") {
      messageBox.classList.add("fcf-error");
    }

    messageBox.textContent = text || "";
    messageBox.hidden = !text;
  }

  function scrollMessageIntoView(form) {
    var messageBox = form.querySelector(".fcf-message");

    if (!messageBox || messageBox.hidden) {
      return;
    }

    try {
      messageBox.scrollIntoView({
        behavior: "smooth",
        block: "center"
      });
    } catch (error) {
      messageBox.scrollIntoView();
    }
  }

  function getFieldValue(form, name) {
    var field = form.querySelector('[name="' + name + '"]');
    return field ? field.value : "";
  }

  function setFieldValue(scope, name, value) {
    var field = scope.querySelector('[name="' + name + '"]');

    if (field) {
      field.value = value || "";
    }
  }

  function isChecked(form, name) {
    var field = form.querySelector('[name="' + name + '"]');
    return field ? field.checked : false;
  }

  function buildFormHtml(container, settings) {
    var texts = getTexts(container);
    var formSlug = container.getAttribute("data-frappe-contact-form") || "main";
    var captchaProvider = getCaptchaProvider(settings);

    var nameLabel = container.getAttribute("data-fcf-label-name") || texts.name;
    var emailLabel = container.getAttribute("data-fcf-label-email") || texts.email;
    var phoneLabel = container.getAttribute("data-fcf-label-phone") || texts.phone;
    var subjectLabel = container.getAttribute("data-fcf-label-subject") || texts.subject;
    var messageLabel = container.getAttribute("data-fcf-label-message") || texts.message;
    var buttonLabel = container.getAttribute("data-fcf-button-label") || texts.send;
    var consentLabel =
      container.getAttribute("data-fcf-consent-label") ||
      settings.consent_label ||
      texts.consentFallback;

    var includeSubject = container.getAttribute("data-fcf-hide-subject") !== "1";
    var includePhone = container.getAttribute("data-fcf-hide-phone") !== "1";

    var startedAt = Date.now();

    var html = "";
    html += '<form class="fcf-form" data-fcf-form="' + escapeHtml(formSlug) + '" novalidate>';
    html += '<input type="hidden" name="form_slug" value="' + escapeHtml(formSlug) + '">';
    html += '<input type="hidden" name="started_at" value="' + escapeHtml(startedAt) + '">';
    html += '<input type="hidden" name="captcha_token" value="">';
    html += '<input type="hidden" name="captcha_action" value="">';

    html += '<div class="fcf-field">';
    html += '<label class="fcf-label" for="fcf-name-' + escapeHtml(formSlug) + '">' + escapeHtml(nameLabel) + ' *</label>';
    html += '<input class="fcf-input" id="fcf-name-' + escapeHtml(formSlug) + '" type="text" name="name" autocomplete="name" required>';
    html += "</div>";

    html += '<div class="fcf-field">';
    html += '<label class="fcf-label" for="fcf-email-' + escapeHtml(formSlug) + '">' + escapeHtml(emailLabel) + ' *</label>';
    html += '<input class="fcf-input" id="fcf-email-' + escapeHtml(formSlug) + '" type="email" name="email" autocomplete="email" required>';
    html += "</div>";

    if (includePhone) {
      html += '<div class="fcf-field">';
      html += '<label class="fcf-label" for="fcf-phone-' + escapeHtml(formSlug) + '">' + escapeHtml(phoneLabel) + '</label>';
      html += '<input class="fcf-input" id="fcf-phone-' + escapeHtml(formSlug) + '" type="tel" name="phone" autocomplete="tel">';
      html += "</div>";
    }

    if (includeSubject) {
      html += '<div class="fcf-field">';
      html += '<label class="fcf-label" for="fcf-subject-' + escapeHtml(formSlug) + '">' + escapeHtml(subjectLabel) + '</label>';
      html += '<input class="fcf-input" id="fcf-subject-' + escapeHtml(formSlug) + '" type="text" name="subject">';
      html += "</div>";
    } else {
      html += '<input type="hidden" name="subject" value="' + escapeHtml(container.getAttribute("data-fcf-subject") || "New message") + '">';
    }

    html += '<div class="fcf-field">';
    html += '<label class="fcf-label" for="fcf-message-' + escapeHtml(formSlug) + '">' + escapeHtml(messageLabel) + ' *</label>';
    html += '<textarea class="fcf-textarea" id="fcf-message-' + escapeHtml(formSlug) + '" name="message" rows="6" required></textarea>';
    html += "</div>";

    html += '<div class="fcf-honeypot-wrap" aria-hidden="true">';
    html += '<label>Website</label>';
    html += '<input class="fcf-honeypot" type="text" name="website" autocomplete="off" tabindex="-1">';
    html += "</div>";

    if (captchaProvider === PROVIDER_TURNSTILE && settings.turnstile_site_key) {
      html += '<div class="fcf-turnstile" data-fcf-turnstile></div>';
    }

    if (captchaProvider === PROVIDER_RECAPTCHA_V2 && settings.recaptcha_site_key) {
      html += '<div class="fcf-recaptcha-v2" data-fcf-recaptcha-v2></div>';
    }

    if (settings.consent_required) {
      html += '<label class="fcf-consent">';
      html += '<input type="checkbox" name="consent" value="1" required>';
      html += '<span>' + escapeHtml(consentLabel) + '</span>';
      html += "</label>";
    } else {
      html += '<input type="hidden" name="consent" value="1">';
    }

    html += '<button class="fcf-button" type="submit">' + escapeHtml(buttonLabel) + '</button>';
    html += '<div class="fcf-message" role="status" aria-live="polite" hidden></div>';
    html += "</form>";

    return html;
  }

  function renderTurnstile(container, settings) {
    return loadTurnstileScript().then(function () {
      var form = container.querySelector(".fcf-form");
      var target = container.querySelector("[data-fcf-turnstile]");

      if (!form || !target || !window.turnstile) {
        return;
      }

      window.turnstile.render(target, {
        sitekey: settings.turnstile_site_key,
        callback: function (token) {
          setFieldValue(form, "captcha_token", token || "");
          setFieldValue(form, "captcha_action", "turnstile");
        },
        "expired-callback": function () {
          setFieldValue(form, "captcha_token", "");
          setFieldValue(form, "captcha_action", "");
        },
        "error-callback": function () {
          setFieldValue(form, "captcha_token", "");
          setFieldValue(form, "captcha_action", "");
        }
      });
    });
  }

  function renderRecaptchaV2(container, settings) {
    return loadRecaptchaV2Script().then(function () {
      var form = container.querySelector(".fcf-form");
      var target = container.querySelector("[data-fcf-recaptcha-v2]");

      if (!form || !target || !window.grecaptcha || !window.grecaptcha.render) {
        return;
      }

      var widgetId = window.grecaptcha.render(target, {
        sitekey: settings.recaptcha_site_key,
        callback: function (token) {
          setFieldValue(form, "captcha_token", token || "");
          setFieldValue(form, "captcha_action", "recaptcha_v2");
        },
        "expired-callback": function () {
          setFieldValue(form, "captcha_token", "");
          setFieldValue(form, "captcha_action", "");
        },
        "error-callback": function () {
          setFieldValue(form, "captcha_token", "");
          setFieldValue(form, "captcha_action", "");
        }
      });

      target.setAttribute("data-fcf-widget-id", String(widgetId));
    });
  }

  function renderCaptchaIfNeeded(container, settings) {
    var provider = getCaptchaProvider(settings);

    if (provider === PROVIDER_TURNSTILE && settings.turnstile_site_key) {
      return renderTurnstile(container, settings);
    }

    if (provider === PROVIDER_RECAPTCHA_V2 && settings.recaptcha_site_key) {
      return renderRecaptchaV2(container, settings);
    }

    return Promise.resolve();
  }

  function executeRecaptchaV3(form, settings) {
    var siteKey = settings.recaptcha_site_key || "";
    var action = settings.recaptcha_v3_action || "contact_form";

    if (!siteKey) {
      return Promise.reject(new Error("Google reCAPTCHA v3 site key is missing."));
    }

    return loadRecaptchaV3Script(siteKey).then(function () {
      return new Promise(function (resolve, reject) {
        if (!window.grecaptcha || !window.grecaptcha.ready || !window.grecaptcha.execute) {
          reject(new Error("Google reCAPTCHA v3 is not ready."));
          return;
        }

        window.grecaptcha.ready(function () {
          window.grecaptcha
            .execute(siteKey, { action: action })
            .then(function (token) {
              setFieldValue(form, "captcha_token", token || "");
              setFieldValue(form, "captcha_action", action);
              resolve();
            })
            .catch(function (error) {
              reject(error);
            });
        });
      });
    });
  }

  function executeCaptchaBeforeSubmit(form, settings) {
    var provider = getCaptchaProvider(settings);

    if (provider === PROVIDER_RECAPTCHA_V3) {
      return executeRecaptchaV3(form, settings);
    }

    return Promise.resolve();
  }

  function resetCaptcha(container, settings) {
    var provider = getCaptchaProvider(settings);

    setFieldValue(container, "captcha_token", "");
    setFieldValue(container, "captcha_action", "");

    if (provider === PROVIDER_TURNSTILE && window.turnstile) {
      try {
        window.turnstile.reset();
      } catch (error) {
        // Ignore reset issues.
      }
    }

    if (provider === PROVIDER_RECAPTCHA_V2 && window.grecaptcha) {
      try {
        var target = container.querySelector("[data-fcf-recaptcha-v2]");
        var widgetId = target ? target.getAttribute("data-fcf-widget-id") : null;

        if (widgetId !== null && widgetId !== "") {
          window.grecaptcha.reset(Number(widgetId));
        } else {
          window.grecaptcha.reset();
        }
      } catch (error) {
        // Ignore reset issues.
      }
    }
  }

  function collectPayload(form) {
    return {
      name: getFieldValue(form, "name"),
      email: getFieldValue(form, "email"),
      phone: getFieldValue(form, "phone"),
      subject: getFieldValue(form, "subject"),
      message: getFieldValue(form, "message"),
      form_slug: getFieldValue(form, "form_slug") || form.getAttribute("data-fcf-form") || "main",
      captcha_token: getFieldValue(form, "captcha_token"),
      captcha_action: getFieldValue(form, "captcha_action"),
      honeypot: getFieldValue(form, "honeypot"),
      website: getFieldValue(form, "website"),
      started_at: getFieldValue(form, "started_at"),
      consent: isChecked(form, "consent") ? "1" : getFieldValue(form, "consent")
    };
  }

  function attachSubmitHandler(container, settings) {
    var form = container.querySelector(".fcf-form");

    if (!form) {
      return;
    }

    var texts = getTexts(container);
    var button = form.querySelector(".fcf-button");
    var originalButtonText = button ? button.textContent : texts.send;

    form.addEventListener("submit", function (event) {
      event.preventDefault();

      if (!form.checkValidity()) {
        form.reportValidity();
        return;
      }

      setMessage(form, "", "");

      if (button) {
        button.disabled = true;
        button.textContent = texts.sending;
      }

      executeCaptchaBeforeSubmit(form, settings)
        .then(function () {
          return fetchJson(SUBMIT_ENDPOINT, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "Accept": "application/json"
            },
            body: JSON.stringify(collectPayload(form))
          });
        })
        .then(function (result) {
          if (result && result.ok) {
            setMessage(form, "success", result.message || settings.success_message || texts.successFallback);
            form.reset();

            var startedAtField = form.querySelector('[name="started_at"]');
            if (startedAtField) {
              startedAtField.value = Date.now();
            }

            resetCaptcha(container, settings);
            scrollMessageIntoView(form);
          } else {
            setMessage(form, "error", (result && result.error) || texts.errorFallback);
            scrollMessageIntoView(form);
          }
        })
        .catch(function () {
          setMessage(form, "error", texts.captchaError || texts.networkError);
          scrollMessageIntoView(form);
        })
        .finally(function () {
          if (button) {
            button.disabled = false;
            button.textContent = originalButtonText;
          }
        });
    });
  }

  function renderContainer(container) {
    var noCss = container.getAttribute("data-fcf-no-css") === "1";

    if (!noCss) {
      injectCssOnce();
    }

    fetchJson(PUBLIC_SETTINGS_ENDPOINT, {
      method: "GET",
      headers: {
        "Accept": "application/json"
      }
    })
      .then(function (settings) {
        var texts = getTexts(container);

        if (!settings || !settings.ok || !settings.enabled) {
          container.innerHTML =
            '<div class="fcf-message fcf-error">' + escapeHtml(texts.unavailable) + "</div>";
          return;
        }

        container.innerHTML = buildFormHtml(container, settings);
        return renderCaptchaIfNeeded(container, settings).then(function () {
          attachSubmitHandler(container, settings);
        });
      })
      .catch(function () {
        var texts = getTexts(container);
        container.innerHTML =
          '<div class="fcf-message fcf-error">' + escapeHtml(texts.networkError) + "</div>";
      });
  }

  function init() {
    var containers = document.querySelectorAll("[data-frappe-contact-form]");

    Array.prototype.forEach.call(containers, function (container) {
      if (container.getAttribute("data-fcf-rendered") === "1") {
        return;
      }

      container.setAttribute("data-fcf-rendered", "1");
      renderContainer(container);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  window.FrappeContactForm = {
    init: init
  };
})();
