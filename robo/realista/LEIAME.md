# Vídeos no estilo realista

`python robo/realista/montar.py ROTEIRO.json PASTA` (com `PYTHONUTF8=1`; precisa de ffmpeg, edge-tts, numpy e pillow; ~1 min por vídeo).

PASTA tem `cenas/<id>.mp4` (Pexels) e `fotos/` (foto real do anúncio, grande). Saem `realista-<n>.mp4` e `f<n>.jpg` (7 quadros para conferir).

## Roteiro
São sempre 6 falas, 5 textos e 6 cenas. A fala 6 é o preço por extenso; "Comenta EU QUERO..." entra sozinho.

```json
{"n": 13, "foto": "13.png", "modo": "cena",
 "voz": ["Falta um apoio do lado do sofá?", "Olha essas mesinhas de canto!", "Cabe o seu café,", "o livro, a revista,", "e são duas mesas no kit!", "As duas por sessenta reais e noventa."],
 "txt": [["Falta um apoio", "do lado do sofá?"], ["Mesinhas pé palito"], ["Pro café"], ["Pro livro e a revista"], ["São 2 mesas no kit"]],
 "preco": "R$ 60,90", "sub": "Kit com 2 mesas · branco fosco",
 "segs": [{"cena": "6245711", "inicio": 2}, {"largura": 1080, "y": 860}, {"cena": "31994495", "inicio": 0.3},
          {"cena": "8074990", "inicio": 2.5}, {"corte": [0, 0, 1, 0.62], "largura": 1500, "y": 860}, {"largura": 1080, "y": 980}]}
```

- `modo`: `"branco"` se a foto tem fundo branco liso (precisa de `"cor": [r, g, b]`, um tom claro para o fundo); `"cena"` se a foto já tem ambiente.
- Cena de vídeo: `cena` (id do Pexels), `inicio` em segundos, `filtro` do ffmpeg (opcional).
- Cena do produto: `largura` em px, `y` do centro (tela 1080x1920), `corte` [esq, topo, dir, base] de 0 a 1, `x` (0 a 1, ponto da foto que fica no meio), `zoom`, `foto` (outra foto). O produto aparece nas cenas 2, 5 e 6; deixe livre o alto da tela na 6 (preço em y 225 a 450).
- `aviso`: troca o selo do alto. Saúde: `"Imagens ilustrativas · #publi · não substitui consulta médica"`.

## Regras do roteiro
- Antes de escrever os roteiros, leia `aprendizados.md` nesta pasta: siga "Usar agora" e aplique o que está "Em teste nesta semana" só nos números indicados. As regras deste arquivo valem mais.
- 0 a 3 s: dor ou pergunta do dia a dia, com uma cena que mostre isso. Depois 1 ou 2 benefícios que dá para VER, depois o preço. Ganchos bem diferentes entre si. Falas curtas (até 7 palavras); vídeo entre 12 e 16 s.
- Só diga o que está no anúncio. Nada de promessa de saúde, de "o melhor" ou de prazo.
- Texto na tela: até uns 24 caracteres por linha (o programa para se não couber).

## Regras das cenas
- Só Pexels (licença grátis). Vertical, SEM rosto (mãos, costas, objetos), porque a licença não deixa sugerir que a pessoa recomenda o produto.
- Nunca mostrar produto parecido de outra marca nem logotipo: quem vê acharia que é o anunciado. O produto só aparece na foto real.
- A foto do produto não pode ser alterada a ponto de mudar cor, tamanho ou peças.
