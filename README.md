# Hidden Ingredient Detector

Take a photo of a food label and see how much sugar is in it, also when the sugar is called *invert syrup*, *maltose* or *jaggery*.

**[Try it](https://kashish-g1.github.io/hidden-ingredient-detector/)**, with your own packet or with the example.

![A label becomes an answer: high in sugar, five names for sugar with their amounts, and a claim on the front that isn't true](docs/demo.webp)

## What it does

- **Gives a clear answer.** Low, medium or high in sugar, with one sugar cube for every 4 g in 100 g.
- **Reads the exact amount from the nutrition table**, and turns it into sugar cubes. If the table is on another side of the packet, a second photo is enough.
- **Works out amounts that the packet doesn't print.** Labels list ingredients from most to least. Together with the few percentages on a label, that gives the least and the most there can be of each sugar.
- **Checks the front.** A photo of the front is enough to compare claims like "No preservatives" or "Made with real honey" with the ingredient list, next to what Indian rules say.
- **Lists the allergens** in the ingredients, and in the packet's own "May contain" line.
- **Says when it isn't sure.** A photo that is hard to read gets no rating, only a tip for a better one.

## How it works

```mermaid
flowchart LR
    photo[Photo] --> read[Read the text]
    read --> cut[Find the<br/>ingredient list]
    cut --> split[Split it into<br/>ingredients]
    split --> sugar[Look up<br/>sugar names]
    split --> share[Work out<br/>the amounts]
    split --> allergens[Look up<br/>allergens]
    read --> table[Read the<br/>nutrition table]
    sugar --> rate[Rate it]
    share --> rate
    table --> rate
```

Each step is one small file in [`api/app/pipeline`](api/app/pipeline) with its own tests. The names are data, not code: [`dictionary`](dictionary) has 249 names for sugar, 21 allergens and 53 kinds of claims, each with its source.

| Part | Made with |
| --- | --- |
| API | Python, FastAPI, RapidOCR on ONNX Runtime, RapidFuzz |
| Web page | TypeScript, React, Tailwind CSS, Vite |
| Tests | pytest, Vitest, Testing Library |
| Hosting | Docker, GitHub Actions, Azure Container Apps, GitHub Pages |

## How accurate it is

Packets are round, shiny and photographed by hand, so the app is measured on real ones.

### The ingredient list

There are 50 photos of Indian packets, picked at random from Open Food Facts. Six of them show no complete ingredient list in English. Of the others, 24 are for practice: what goes wrong there gets fixed. The other 20 are only for measuring, so nothing is made to fit them. They were 21, until one of them helped to find a bug and became a practice photo.

On those 20 photos, the app

- found 24 of the 25 sugars,
- gave 19 of the 20 labels the rating that their exact text gets,
- read half of the lists at least 99% right, and
- asked for a better photo of 2. Four of its five wrong answers are on those two.

The hard part is bent text. Text readers expect straight lines, but on a can or a soft packet they are curved. So the app follows every line along its curve, and pulls it straight before it is read:

![A curved ingredient list with an outline around every line, and the same lines pulled straight](docs/bent-lines.webp)

Together with a second, closer look at the text, this made the biggest difference. Measured on 21 photos, the app accepted 19 instead of 15, and the typical list went from 90% to 99% right. The number of sugars it found stayed the same.

The texts to compare with are in [`eval/labels.yaml`](eval/labels.yaml). To measure it yourself:

```sh
cd api && uv run python -m app.measure test
```

### The nutrition table

The exact amount of sugar was checked on 300 other photos of Indian packets, none of them used while building it. The app gave an answer for 143, and 141 of those were right. What caused the two mistakes has been fixed since. For the others it says what is missing: about 90 couldn't be read well enough, and on about 70 it found no column for 100 g, as many packets only print the amounts for one serving.

A wrong number is worse than none, so the app checks its own reading. Food has about 4 kcal in every gram of protein or carbohydrate, and 9 in every gram of fat. If the numbers don't add up to the energy on the packet, one of them was probably misread, and the app doesn't use the table. This sum works out for 93% of 14,517 Indian packets in Open Food Facts.

## Decisions

- **Rules instead of a language model.** Every answer can point to the words on the packet and to the reason, it is the same every time, and a photo costs nothing.
- **Ranges instead of guesses.** Most packets don't say how much sugar they have. The app shows what the order of the list proves, and nothing more.
- **A free text reader on our own server.** RapidOCR needs no graphics card and no paid service, and photos don't go to another company.
- **No database.** Photos are read and forgotten. Recent results stay in the visitor's browser, so there is nothing to leak.
- **The page and the API live apart.** The API sleeps when nobody uses it, so it fits into the free amount of Azure Container Apps, about 25 hours a month. The page opens at once, and wakes the API up while people choose a photo. That takes about 7 seconds.

## Run it

With [Docker](https://docs.docker.com/get-started/get-docker/):

```sh
docker build --tag detector .
docker run --publish 8000:8000 detector
```

Then open http://localhost:8000. The app needs less than 1 GB of memory.

To work on the code, install [uv](https://docs.astral.sh/uv/) and Node.js 24, and start the two parts in two terminals:

```sh
cd api && uv run fastapi dev app/main.py --port 8001
cd web && npm install && npm run dev
```

## Test it

```sh
cd api && uv run pytest
cd web && npm test
```

GitHub runs all tests for every pull request, builds the Docker image and lets it read a label. After a merge, it puts the new version online:

```mermaid
flowchart LR
    merge[Merge] --> tests[Tests] --> image[Docker image] --> api[API on Azure]
    api --> page[Page on<br/>GitHub Pages]
```

[`deploy/setup.sh`](deploy/setup.sh) prepares Azure and GitHub for that. There are no passwords in it: GitHub proves to Azure which repository is asking.

## Sources and licences

Some names for sugar ([`sugars_off.yaml`](dictionary/sugars_off.yaml)) and the photos and products used for measuring come from [Open Food Facts](https://world.openfoodfacts.org), a database made by volunteers. They are available under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/), and the photos under [CC BY-SA](https://creativecommons.org/licenses/by-sa/3.0/). Other names come from [UCSF SugarScience](https://sugarscience.ucsf.edu/hidden-in-plain-sight/) and from the rules of [FSSAI](https://www.fssai.gov.in), the food authority of India.

The app is a rule of thumb, not medical advice. Always check the packet, above all for allergens.
