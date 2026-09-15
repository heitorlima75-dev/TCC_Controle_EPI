// ============================================================
// CONTROLE DO HISTÓRICO DO NAVEGADOR
// ============================================================

window.addEventListener("pageshow", (evento) => {
    const navegacoes = performance.getEntriesByType(
        "navigation"
    );

    const tipoNavegacao = (
        navegacoes.length > 0
            ? navegacoes[0].type
            : null
    );

    const voltouPeloHistorico = (
        evento.persisted
        || tipoNavegacao === "back_forward"
    );

    if (voltouPeloHistorico) {
        window.location.reload();
    }
});


// ============================================================
// CONTROLE DOS MODAIS
// ============================================================

document.addEventListener("DOMContentLoaded", () => {
    const botoesAbrir = document.querySelectorAll(
        "[data-abrir-modal]"
    );

    const modais = document.querySelectorAll(
        "[data-modal]"
    );

    function modalEstaAberto(modal) {
        return (
            modal.classList.contains("flex")
            && !modal.classList.contains("hidden")
        );
    }

    function atualizarRolagemPagina() {
        const existeModalAberto = Array.from(
            modais
        ).some(modalEstaAberto);

        document.body.classList.toggle(
            "overflow-hidden",
            existeModalAberto
        );
    }

    function abrirModal(modal) {
        modal.classList.remove("hidden");
        modal.classList.add("flex");
        modal.setAttribute(
            "aria-hidden",
            "false"
        );

        atualizarRolagemPagina();

        const primeiroCampo = modal.querySelector(
            "input, select, textarea, button"
        );

        if (primeiroCampo) {
            primeiroCampo.focus();
        }
    }

    function fecharModal(modal) {
        modal.classList.remove("flex");
        modal.classList.add("hidden");
        modal.setAttribute(
            "aria-hidden",
            "true"
        );

        atualizarRolagemPagina();

        const nomeModal = modal.dataset.modal;

        const botaoAbrir = document.querySelector(
            `[data-abrir-modal="${nomeModal}"]`
        );

        if (botaoAbrir) {
            botaoAbrir.focus();
        }
    }

    botoesAbrir.forEach((botao) => {
        botao.addEventListener("click", () => {
            const nomeModal = (
                botao.dataset.abrirModal
            );

            const modal = document.querySelector(
                `[data-modal="${nomeModal}"]`
            );

            if (modal) {
                abrirModal(modal);
            }
        });
    });

    modais.forEach((modal) => {
        const botoesFechar = modal.querySelectorAll(
            "[data-fechar-modal]"
        );

        botoesFechar.forEach((botao) => {
            botao.addEventListener(
                "click",
                () => {
                    fecharModal(modal);
                }
            );
        });

        modal.addEventListener(
            "click",
            (evento) => {
                if (evento.target === modal) {
                    fecharModal(modal);
                }
            }
        );
    });

    document.addEventListener(
        "keydown",
        (evento) => {
            if (evento.key !== "Escape") {
                return;
            }

            modais.forEach((modal) => {
                if (modalEstaAberto(modal)) {
                    fecharModal(modal);
                }
            });
        }
    );

    atualizarRolagemPagina();
});