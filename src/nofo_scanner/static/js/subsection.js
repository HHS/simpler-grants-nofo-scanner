/* ============================================================================
 * Subsection AI helper widget
 * - Prompt selection + preview
 * - Streaming response into a messages list
 * ========================================================================== */

$(function () {
  /* ------------------------------------------------------------------------
   * DOM refs + config
   * ---------------------------------------------------------------------- */

  const $form = $("#ai-form");
  const $output = $("#analysis-output");
  const $list = $("#analysis-messages");

  const $details = $("#prompt-details");
  const detailsEl = $details.get(0);

  const $textarea = $("#prompt-textarea");
  const $hint = $("#prompt-hint");

  // Data from server (embedded JSON script tag)
  const promptDataEl = document.getElementById("prompt-data");
  const promptData = JSON.parse(promptDataEl.textContent);

  const PRESET_PROMPTS = promptData.presetPrompts;
  const DEFAULT_KEY = promptData.defaultKey;
  const FK_SCORE = promptData.fkScore;
  const READING_LEVEL = promptData.readingLevel;

  const LOADING_GIF_URL = "/static/img/loading-horse.gif";
  const RENDER_MARKDOWN_URL = "/render-markdown";

  /* ------------------------------------------------------------------------
   * Helpers
   * ---------------------------------------------------------------------- */

  /** Return the selected prompt key (falls back to analyze_complexity). */
  function getSelectedPromptKey() {
    return (
      $form.find("input[name='prompt_key']:checked").val() ||
      "analyze_complexity"
    );
  }

  /** Update the hint + textarea state based on the selected prompt. */
  function setPromptUI(promptKey) {
    const preset =
      PRESET_PROMPTS[promptKey] || PRESET_PROMPTS["analyze_complexity"];

    if ((preset.prompt || "").trim()) {
      $hint.text(`This is the prompt for "${preset.label}"`);
      $textarea.val(preset.prompt || "").prop("disabled", true);
      return;
    }

    $hint.text("Add your custom prompt. Include an approximate answer length.");
    $textarea.val("").prop("disabled", false);
    if (detailsEl) detailsEl.open = true;
    $textarea.trigger("focus");
  }

  /** Enable/disable the loading UI for the form. */
  function setFormLoading(isLoading) {
    $form.toggleClass("ai-form--loading", isLoading);

    $button = $form.find(".usa-button[type='submit']");

    if (isLoading) {
      $button
        .data("original-text", $button.text())
        .text("Loading…")
        .prop("disabled", true)
        .attr("aria-busy", "true");
    } else {
      $button
        .text($button.data("original-text"))
        .prop("disabled", false)
        .removeAttr("aria-busy");
    }
  }

  /** Create the message <li> and prepend it to the list. Returns message handles. */
  function createMessageItem() {
    const startedAtMs = Date.now();
    const time_of_day = new Date().toLocaleTimeString([], {
      hour: "numeric",
      minute: "2-digit",
    });

    const $li = $(`
      <li class="analysis-messages--message">
        <div class="js-ts--container"><span class="js-ts"></span></div>
        <div class="js-dur--container">Completed in<span class="js-dur"></span></div>
        <hr>
        <div class="js-msg usa-prose">
          <img src="${LOADING_GIF_URL}" alt="Loading…" class="ai-loading-gif">
        </div>
      </li>
    `);

    $li.find(".js-ts").text(time_of_day);
    $li.find(".js-dur").text("…");

    const $msg = $li.find(".js-msg");
    $list.prepend($li);

    return { $li, $msg, startedAtMs };
  }

  /** Set the duration display for a message item. */
  function setDuration($li, startedAtMs) {
    const seconds = (Date.now() - startedAtMs) / 1000;
    $li.find(".js-dur").text(" " + seconds.toFixed(1) + "s");
  }

  /** Ensure the output pane is visible (does not clear previous messages). */
  function showOutputPane() {
    $output.removeAttr("hidden");
  }

  /** Build the FormData for the request, including FK stats and prompt content. */
  function buildRequestFormData(formEl) {
    const formData = new FormData(formEl);

    formData.append("fkscore", FK_SCORE);
    formData.append("reading_level", READING_LEVEL);

    const key = getSelectedPromptKey();
    formData.set("prompt_key", key);

    if (key === "custom") {
      formData.set("prompt", ($textarea.val() || "").trim());
    } else {
      formData.set("prompt", (PRESET_PROMPTS[key]?.prompt || "").trim());
    }

    return formData;
  }

  /** POST markdown to server and return rendered HTML (or null if it fails). */
  async function renderMarkdownToHtml(markdown) {
    try {
      const resp = await fetch(RENDER_MARKDOWN_URL, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Requested-With": "XMLHttpRequest",
        },
        body: JSON.stringify({ markdown }),
      });

      if (!resp.ok) return null;
      return await resp.text();
    } catch {
      return null;
    }
  }

  /**
   * Stream the response body into $msg as plain text.
   * Returns the full markdown string when complete.
   */
  async function streamToMessage(response, $msg) {
    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    let fullMarkdown = "";
    let hasStreamedText = false;

    // Read loop
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value, { stream: true });
      fullMarkdown += chunk;

      if (!hasStreamedText && chunk.trim().length) {
        hasStreamedText = true;
        $msg.empty(); // removes loading gif
      }

      $msg.text(fullMarkdown);
    }

    return fullMarkdown;
  }

  /** Finalize message: set duration and replace message content with rendered HTML. */
  async function finalizeMessage({ $li, $msg, startedAtMs }, fullMarkdown) {
    setDuration($li, startedAtMs);

    const html = await renderMarkdownToHtml(fullMarkdown);
    if (html) $msg.html(html);
    else $msg.text(fullMarkdown);
  }

  /** Handle a failed request by writing an error into this message item. */
  function failMessage({ $li, $msg, startedAtMs }, message) {
    $msg.text(message);
    setDuration($li, startedAtMs);
  }

  /* ------------------------------------------------------------------------
   * Init
   * ---------------------------------------------------------------------- */

  setPromptUI(DEFAULT_KEY);

  $form.on("change", "input[name='prompt_key']", function () {
    setPromptUI(this.value);
  });

  /* ------------------------------------------------------------------------
   * Submit handler
   * ---------------------------------------------------------------------- */

  $form.on("submit", async function (e) {
    e.preventDefault();

    setFormLoading(true);
    showOutputPane();

    const msgItem = createMessageItem();
    const formData = buildRequestFormData(this);

    try {
      const response = await fetch(this.action, {
        method: "POST",
        body: formData,
        headers: { "X-Requested-With": "XMLHttpRequest" },
      });

      if (!response.ok) {
        failMessage(msgItem, "Request failed: " + response.status);
        return;
      }

      const fullMarkdown = await streamToMessage(response, msgItem.$msg);
      await finalizeMessage(msgItem, fullMarkdown);
    } catch (err) {
      failMessage(msgItem, "Request error: " + err);
    } finally {
      setFormLoading(false);
    }
  });
});
