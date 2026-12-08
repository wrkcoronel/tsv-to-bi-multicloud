const CHAVE_DO_TEMA = "tema";

function temaDoSistema() {
  const prefereEscuro = window.matchMedia("(prefers-color-scheme: dark)").matches;
  if (prefereEscuro) {
    return "escuro";
  }
  return "claro";
}

function temaInicial() {
  const temaSalvo = localStorage.getItem(CHAVE_DO_TEMA);
  if (temaSalvo) {
    return temaSalvo;
  }
  return temaDoSistema();
}

function aplicarTema(tema) {
  document.documentElement.dataset.tema = tema;
}

function trocarTema() {
  let novoTema = "escuro";
  if (document.documentElement.dataset.tema === "escuro") {
    novoTema = "claro";
  }
  aplicarTema(novoTema);
  localStorage.setItem(CHAVE_DO_TEMA, novoTema);
}

function abrirOuFecharSumario() {
  document.body.classList.toggle("sumario-aberto");
}

function fecharSumario() {
  document.body.classList.remove("sumario-aberto");
}

function marcarNoSumario(idDaSecao) {
  const links = document.querySelectorAll(".sumario a");
  for (const link of links) {
    const ehASecaoAtual = link.getAttribute("href") === "#" + idDaSecao;
    link.classList.toggle("atual", ehASecaoAtual);
  }
}

function acompanharSecoes() {
  const secoes = document.querySelectorAll(".artigo section[id]");
  const observador = new IntersectionObserver(function (entradas) {
    for (const entrada of entradas) {
      if (entrada.isIntersecting) {
        marcarNoSumario(entrada.target.id);
      }
    }
  }, { rootMargin: "-20% 0px -70% 0px" });

  for (const secao of secoes) {
    observador.observe(secao);
  }
}

function prepararPagina() {
  document.querySelector("#botao-tema").addEventListener("click", trocarTema);
  document.querySelector("#botao-sumario").addEventListener("click", abrirOuFecharSumario);

  const linksDoSumario = document.querySelectorAll(".sumario a");
  for (const link of linksDoSumario) {
    link.addEventListener("click", fecharSumario);
  }

  acompanharSecoes();
}

aplicarTema(temaInicial());
document.addEventListener("DOMContentLoaded", prepararPagina);
