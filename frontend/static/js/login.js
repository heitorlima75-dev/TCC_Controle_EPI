document.addEventListener(
    "DOMContentLoaded",
    () => {
        const campoSenha = document.querySelector(
            "#senha"
        );

        const botaoAlternar = document.querySelector(
            "#alternar-visibilidade-senha"
        );

        const iconeMostrar = document.querySelector(
            "#icone-mostrar-senha"
        );

        const iconeOcultar = document.querySelector(
            "#icone-ocultar-senha"
        );


        if (
            !campoSenha
            || !botaoAlternar
            || !iconeMostrar
            || !iconeOcultar
        ) {
            return;
        }


        botaoAlternar.addEventListener(
            "click",
            () => {
                const senhaEstaVisivel = (
                    campoSenha.type === "text"
                );

                campoSenha.type = (
                    senhaEstaVisivel
                        ? "password"
                        : "text"
                );

                iconeMostrar.classList.toggle(
                    "hidden",
                    !senhaEstaVisivel
                );

                iconeOcultar.classList.toggle(
                    "hidden",
                    senhaEstaVisivel
                );

                botaoAlternar.setAttribute(
                    "aria-label",
                    senhaEstaVisivel
                        ? "Mostrar senha"
                        : "Ocultar senha"
                );

                botaoAlternar.setAttribute(
                    "aria-pressed",
                    String(!senhaEstaVisivel)
                );

                campoSenha.focus();
            }
        );
    }
);