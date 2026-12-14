(() => {
  "use strict";
  document.querySelectorAll(".js-ajax-filter").forEach((form) => {
    const results = document.querySelector(form.dataset.results);
    const sentinel = document.getElementById("infinite-scroll-sentinel");
    const endpoint = form.dataset.endpoint;
    const input = form.querySelector('input[name="q"]');
    const sort = form.querySelector('select[name="sort"]');
    const button = form.querySelector('button[type="submit"]');
    const reset = form.querySelector(".js-filter-reset");
    if (!results || !endpoint) return;

    let timer;
    let controller;

    const makeUrl = () => {
      const params = new URLSearchParams(new FormData(form));
      [...params.entries()].forEach(([key, value]) => {
        if (!value) params.delete(key);
      });
      
      params.delete("page");
      const query = params.toString();
      return query ? `${endpoint}?${query}` : endpoint;
    };

    const refresh = async (push = true) => {
      const url = makeUrl();
      if (controller) controller.abort();
      controller = new AbortController();
      results.setAttribute("aria-busy", "true");
      results.classList.add("is-loading");
      if (button) button.disabled = true;

      try {
        const response = await fetch(url, {
          headers: {
            "X-Requested-With": "XMLHttpRequest",
            Accept: "application/json",
          },
          signal: controller.signal,
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);

        const data = await response.json();
        results.innerHTML = data.html;

        if (sentinel) {
          sentinel.dataset.hasNext = data.has_next ? "true" : "false";
          sentinel.dataset.nextPage = data.next_page || "";
        }

        if (push) history.pushState({ ajaxFilter: true }, "", url);
      } catch (error) {
        if (error.name !== "AbortError") {
          console.error("Не удалось обновить результаты поиска:", error);
        }
      } finally {
        results.setAttribute("aria-busy", "false");
        results.classList.remove("is-loading");
        if (button) button.disabled = false;
      }
    };

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      clearTimeout(timer);
      refresh();
    });

    if (input) {
      input.addEventListener("input", () => {
        clearTimeout(timer);
        timer = setTimeout(() => refresh(), 300);
      });
    }

    if (sort) {
      sort.addEventListener("change", () => {
        clearTimeout(timer);
        refresh();
      });
    }

    if (reset) {
      reset.addEventListener("click", (event) => {
        event.preventDefault();
        if (input) input.value = "";
        if (sort) sort.value = "newest";
        clearTimeout(timer);
        refresh();
      });
    }

    window.addEventListener("popstate", () => {
      const params = new URL(window.location.href).searchParams;
      if (input) input.value = params.get("q") || "";
      if (sort) sort.value = params.get("sort") || "newest";
      refresh(false);
    });
  });
})();