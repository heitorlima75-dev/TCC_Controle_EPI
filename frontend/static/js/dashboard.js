document.addEventListener("DOMContentLoaded", () => {
    const botaoAbrir = document.querySelector("[data-abrir-modal]");
    const modal = document.querySelector("[data-modal]");

    if (!botaoAbrir || !modal) {
        return;
    }

    const primeiroCampo = modal.querySelector("input");
    const botoesFechar = modal.querySelectorAll("[data-fechar-modal]");

    function abrirModal() {
        modal.classList.add("modal-visivel");
        modal.setAttribute("aria-hidden", "false");
        primeiroCampo?.focus();
    }

    function fecharModal() {
        modal.classList.remove("modal-visivel");
        modal.setAttribute("aria-hidden", "true");
        botaoAbrir.focus();
    }

    botaoAbrir.addEventListener("click", abrirModal);

    botoesFechar.forEach((botao) => {
        botao.addEventListener("click", fecharModal);
    });

    modal.addEventListener("click", (evento) => {
        if (evento.target === modal) {
            fecharModal();
        }
    });

    document.addEventListener("keydown", (evento) => {
        if (
            evento.key === "Escape"
            && modal.classList.contains("modal-visivel")
        ) {
            fecharModal();
        }
    });
});
