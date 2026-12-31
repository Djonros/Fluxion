// Учёт посещений документации (GoatCounter, без cookies).
// Скрипт был добавлен с async в mkdocs.yml; здесь — учёт SPA-переходов:
// Material for MkDocs подменяет содержимое без перезагрузки страницы.
(function () {
  "use strict";
  if (window.data_goatcounter === undefined && !document.querySelector("script[data-goatcounter]")) {
    var s = document.createElement("script");
    s.async = true;
    s.src = "https://gc.zgo.at/count.js";
    s.dataset.goatcounter = "https://djonros.goatcounter.com/count";
    document.head.appendChild(s);
  }
  document$.subscribe(function () {
    if (window.goatcounter && window.goatcounter.count) {
      window.goatcounter.count({ path: location.pathname + location.search + location.hash });
    }
  });
})();
