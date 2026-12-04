import csv
import html
import json
import os
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from collections import defaultdict
from pathlib import Path


API_URL = os.environ.get("CATALOGO_API_URL", "http://localhost:3000/clothes")
PROJECT_DIR = Path(__file__).resolve().parent
FIELDS = {
    "name": "Nome",
    "category": "Categoria",
    "gender": "Público",
    "size": "Tamanho",
    "color": "Cor",
    "price": "Preço (R$)",
    "stock": "Estoque",
    "photo_url": "URL da foto",
}


class APIError(Exception):
    pass


def api_request(method, item_id=None, payload=None):
    url = API_URL
    if item_id is not None:
        url = "{}/{}".format(API_URL.rstrip("/"), urllib.parse.quote(str(item_id)))

    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"

    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            body = response.read().decode("utf-8")
            return json.loads(body) if body else None
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise APIError("A API respondeu HTTP {}: {}".format(error.code, detail)) from error
    except urllib.error.URLError as error:
        raise APIError(
            "Não foi possível acessar a API em {}. Inicie-a com 'npm run api'. "
            "Detalhe: {}".format(API_URL, error.reason)
        ) from error
    except json.JSONDecodeError as error:
        raise APIError("A API retornou uma resposta JSON inválida.") from error


def get_clothes():
    result = api_request("GET")
    if not isinstance(result, list):
        raise APIError("A API retornou uma lista de roupas inválida.")
    return result


def find_clothing(item_id):
    return api_request("GET", item_id)


def read_required(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("Este campo é obrigatório.")


def read_number(prompt, integer=False, allow_blank=False, default=None):
    while True:
        value = input(prompt).strip().replace(",", ".")
        if allow_blank and not value:
            return default
        try:
            number = int(value) if integer else float(value)
            if number < 0:
                print("Informe um valor igual ou maior que zero.")
                continue
            return number
        except ValueError:
            print("Informe um número válido.")


def read_clothing(existing=None):
    item = {}
    existing = existing or {}
    for field in FIELDS:
        label = FIELDS[field]
        old_value = existing.get(field, "")
        if field in ("price", "stock"):
            is_integer = field == "stock"
            prompt = "{}{}{}: ".format(
                label,
                " [{}]".format(old_value) if old_value != "" else "",
                " (Enter mantém o valor)" if old_value != "" else "",
            )
            item[field] = read_number(
                prompt,
                integer=is_integer,
                allow_blank=old_value != "",
                default=old_value,
            )
        else:
            prompt = "{}{}{}: ".format(
                label,
                " [{}]".format(old_value) if old_value else "",
                " (Enter mantém o valor)" if old_value else "",
            )
            value = input(prompt).strip()
            if value:
                item[field] = value
            elif old_value:
                item[field] = old_value
            else:
                while not value:
                    print("Este campo é obrigatório.")
                    value = input("{}: ".format(label)).strip()
                item[field] = value

    photo_url = item["photo_url"]
    if urllib.parse.urlparse(photo_url).scheme not in ("http", "https"):
        raise ValueError("A URL da foto deve começar com http:// ou https://.")
    return item


def format_price(value):
    return "R$ {:.2f}".format(float(value)).replace(".", ",")


def show_clothes(items):
    if not items:
        print("Nenhuma roupa encontrada.")
        return
    print("\n{:<5} {:<25} {:<16} {:<12} {:<10} {:>10} {:>8}".format(
        "ID", "Nome", "Categoria", "Público", "Tamanho", "Preço", "Estoque"
    ))
    print("-" * 92)
    for item in items:
        print("{:<5} {:<25} {:<16} {:<12} {:<10} {:>10} {:>8}".format(
            str(item.get("id", ""))[:5],
            str(item.get("name", ""))[:25],
            str(item.get("category", ""))[:16],
            str(item.get("gender", ""))[:12],
            str(item.get("size", ""))[:10],
            format_price(item.get("price", 0)),
            str(item.get("stock", ""))[:8],
        ))


def create_clothing():
    print("\nCadastrar roupa")
    item = read_clothing()
    created = api_request("POST", payload=item)
    print("Roupa cadastrada com ID {}.".format(created.get("id")))


def update_clothing():
    item_id = read_required("ID da roupa para atualizar: ")
    existing = find_clothing(item_id)
    if not existing:
        print("Roupa não encontrada.")
        return
    print("Pressione Enter para manter o valor atual.")
    updated = read_clothing(existing)
    api_request("PUT", item_id=item_id, payload=updated)
    print("Roupa atualizada.")


def delete_clothing():
    item_id = read_required("ID da roupa para excluir: ")
    existing = find_clothing(item_id)
    if not existing:
        print("Roupa não encontrada.")
        return
    confirmation = input(
        "Excluir '{}' (ID {})? (s/N): ".format(existing.get("name"), item_id)
    ).strip().lower()
    if confirmation == "s":
        api_request("DELETE", item_id=item_id)
        print("Roupa excluída.")
    else:
        print("Exclusão cancelada.")


def crud_menu():
    actions = {
        "1": lambda: show_clothes(get_clothes()),
        "2": create_clothing,
        "3": update_clothing,
        "4": delete_clothing,
    }
    while True:
        print("\n--- CRUD de roupas ---")
        print("1. Listar roupas")
        print("2. Cadastrar roupa")
        print("3. Atualizar roupa")
        print("4. Excluir roupa")
        print("0. Voltar")
        option = input("Escolha: ").strip()
        if option == "0":
            return
        action = actions.get(option)
        if action:
            action()
        else:
            print("Opção inválida.")


def search_clothes(items, filters, max_price=None):
    matches = []
    for item in items:
        if any(
            str(item.get(field, "")).casefold() != value.casefold()
            for field, value in filters.items()
        ):
            continue
        if max_price is not None and float(item.get("price", 0)) > max_price:
            continue
        matches.append(item)
    return matches


def advanced_search():
    print("\nPesquisa avançada — informe pelo menos dois critérios.")
    criteria = (
        ("name", "Nome (deixe vazio para ignorar): "),
        ("category", "Categoria (deixe vazio para ignorar): "),
        ("gender", "Público (deixe vazio para ignorar): "),
        ("size", "Tamanho (deixe vazio para ignorar): "),
        ("color", "Cor (deixe vazio para ignorar): "),
    )
    filters = {}
    for field, prompt in criteria:
        value = input(prompt).strip()
        if value:
            filters[field] = value
    max_price = None
    max_price_text = input("Preço máximo em R$ (Enter para ignorar): ").strip()
    while max_price_text:
        try:
            max_price = float(max_price_text.replace(",", "."))
            if max_price < 0:
                raise ValueError
            break
        except ValueError:
            print("Informe um preço máximo válido, igual ou maior que zero.")
            max_price_text = input(
                "Preço máximo em R$ (Enter para ignorar): "
            ).strip()
    if len(filters) + (1 if max_price is not None else 0) < 2:
        print("Informe pelo menos dois critérios para pesquisar.")
        return
    results = search_clothes(get_clothes(), filters, max_price)
    show_clothes(results)
    print("{} resultado(s).".format(len(results)))


def build_grouped_chart(items):
    categories = sorted({str(item.get("category", "Sem categoria")) for item in items})
    genders = sorted({str(item.get("gender", "Não informado")) for item in items})
    if not categories or not genders:
        raise ValueError("Não há dados suficientes para gerar o gráfico.")

    grouped = defaultdict(int)
    for item in items:
        category = str(item.get("category", "Sem categoria"))
        gender = str(item.get("gender", "Não informado"))
        grouped[(category, gender)] += 1

    colors = ("#2563eb", "#ec4899", "#16a34a", "#f59e0b", "#7c3aed")
    width = max(680, 160 + len(categories) * 145)
    height = 430
    left, top, chart_width, chart_height = 70, 45, width - 105, 285
    max_value = max(grouped.values())
    max_value = max(max_value, 1)
    group_width = chart_width / len(categories)
    bar_width = min(32, group_width / (len(genders) + 1))
    svg = [
        '<svg viewBox="0 0 {} {}" role="img" aria-label="Roupas por categoria e público">'.format(
            width, height
        ),
        '<text x="{}" y="24" class="axis-title">Quantidade de roupas</text>'.format(left),
    ]

    for tick in range(max_value + 1):
        y = top + chart_height - (tick / max_value) * chart_height
        svg.append(
            '<line x1="{}" y1="{:.1f}" x2="{}" y2="{:.1f}" class="grid"/>'.format(
                left, y, left + chart_width, y
            )
        )
        svg.append(
            '<text x="{}" y="{:.1f}" class="tick" text-anchor="end">{}</text>'.format(
                left - 10, y + 4, tick
            )
        )

    for category_index, category in enumerate(categories):
        center = left + category_index * group_width + group_width / 2
        for gender_index, gender in enumerate(genders):
            value = grouped[(category, gender)]
            bar_height = (value / max_value) * chart_height
            x = center + (gender_index - (len(genders) - 1) / 2) * bar_width - bar_width / 2
            y = top + chart_height - bar_height
            color = colors[gender_index % len(colors)]
            svg.append(
                '<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="{:.1f}" '
                'fill="{}" rx="3"><title>{} / {}: {}</title></rect>'.format(
                    x, y, bar_width - 3, bar_height, color,
                    html.escape(category), html.escape(gender), value
                )
            )
            if value:
                svg.append(
                    '<text x="{:.1f}" y="{:.1f}" class="value" text-anchor="middle">{}</text>'.format(
                        x + (bar_width - 3) / 2, y - 5, value
                    )
                )
        svg.append(
            '<text x="{:.1f}" y="{}" class="category" text-anchor="middle">{}</text>'.format(
                center, top + chart_height + 24, html.escape(category)
            )
        )

    legend_y = height - 28
    legend_x = left
    for index, gender in enumerate(genders):
        x = legend_x + index * 160
        svg.append(
            '<rect x="{}" y="{}" width="13" height="13" fill="{}" rx="2"/>'.format(
                x, legend_y - 10, colors[index % len(colors)]
            )
        )
        svg.append(
            '<text x="{}" y="{}" class="legend">{}</text>'.format(
                x + 19, legend_y + 1, html.escape(gender)
            )
        )
    svg.append("</svg>")

    return """<!doctype html>
<html lang="pt-br"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Gráfico do catálogo</title><style>
body{{font-family:Arial,sans-serif;margin:32px;background:#f8fafc;color:#172033}}
main{{max-width:1100px;margin:auto;background:white;padding:28px;border-radius:14px;box-shadow:0 8px 30px #0f172a12}}
h1{{margin-top:0}}svg{{width:100%;height:auto;overflow:visible}}.grid{{stroke:#e2e8f0}}
.axis-title,.tick,.category,.legend,.value{{font-family:Arial,sans-serif;fill:#475569}}
.axis-title{{font-size:13px}}.tick,.value{{font-size:12px}}.category,.legend{{font-size:13px}}
</style></head><body><main><h1>Roupas por categoria e público</h1>
<p>Contagem de itens da API agrupada por categoria e público.</p>{}</main></body></html>""".format(
        "".join(svg)
    )


def create_chart():
    chart_html = build_grouped_chart(get_clothes())
    output = PROJECT_DIR / "grafico_catalogo.html"
    output.write_text(chart_html, encoding="utf-8")
    webbrowser.open(output.as_uri())
    print("Gráfico salvo em {}.".format(output))


def build_catalog_page(items):
    cards = []
    for item in items:
        image_url = html.escape(str(item.get("photo_url", "")), quote=True)
        cards.append(
            """<article class="card">
<img src="{photo}" alt="{name}" loading="lazy">
<div class="details"><span class="tag">{category}</span>
<h2>{name}</h2><p>{gender} · Tamanho {size} · {color}</p>
<p class="price">{price}</p><p>{stock} unidade(s) em estoque</p></div></article>""".format(
                photo=image_url,
                name=html.escape(str(item.get("name", ""))),
                category=html.escape(str(item.get("category", ""))),
                gender=html.escape(str(item.get("gender", ""))),
                size=html.escape(str(item.get("size", ""))),
                color=html.escape(str(item.get("color", ""))),
                price=format_price(item.get("price", 0)),
                stock=html.escape(str(item.get("stock", ""))),
            )
        )
    empty_message = "<p>Nenhuma roupa cadastrada ainda.</p>" if not cards else ""
    return """<!doctype html>
<html lang="pt-br"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Catálogo de roupas</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f1f5f9;color:#172033;font-family:Arial,sans-serif}}
header{{background:#172554;color:white;padding:36px max(24px,calc((100% - 1180px)/2))}}
header h1{{margin:0 0 8px}}header p{{margin:0;color:#dbeafe}}
main{{max-width:1180px;margin:28px auto;padding:0 20px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:20px}}
.card{{overflow:hidden;background:white;border-radius:12px;box-shadow:0 5px 18px #0f172a12}}
.card img{{display:block;width:100%;height:230px;object-fit:cover;background:#e2e8f0}}
.details{{padding:16px}}.details h2{{font-size:18px;margin:10px 0}}
.details p{{color:#64748b;font-size:14px;margin:8px 0}}
.tag{{color:#1d4ed8;font-size:12px;font-weight:bold;text-transform:uppercase}}
.details .price{{color:#0f172a;font-size:19px;font-weight:bold}}
footer{{text-align:center;padding:24px;color:#64748b;font-size:13px}}
</style></head><body><header><h1>Catálogo de roupas</h1>
<p>Confira os itens disponíveis na nossa coleção.</p></header>
<main><section class="grid">{}</section>{}</main>
<footer>Catálogo gerado a partir dos dados da API.</footer></body></html>""".format(
        "".join(cards), empty_message
    )


def create_catalog_page():
    page = build_catalog_page(get_clothes())
    output = PROJECT_DIR / "catalogo.html"
    output.write_text(page, encoding="utf-8")
    webbrowser.open(output.as_uri())
    print("Página salva em {}.".format(output))


def create_backup():
    items = get_clothes()
    output = PROJECT_DIR / "backup_roupas.csv"
    with output.open("w", newline="", encoding="utf-8-sig") as backup_file:
        writer = csv.DictWriter(backup_file, fieldnames=("id",) + tuple(FIELDS.keys()))
        writer.writeheader()
        for item in items:
            writer.writerow({field: item.get(field, "") for field in writer.fieldnames})
    print("Backup de {} roupa(s) salvo em {}.".format(len(items), output))


def main():
    actions = {
        "1": crud_menu,
        "2": advanced_search,
        "3": create_chart,
        "4": create_catalog_page,
        "5": create_backup,
    }
    while True:
        print("\n=== Catálogo de roupas ===")
        print("1. CRUD (listar, cadastrar, atualizar e excluir)")
        print("2. Pesquisa avançada")
        print("3. Gráfico agrupado por categoria e público")
        print("4. Gerar página Web do catálogo")
        print("5. Gerar backup CSV")
        print("0. Sair")
        option = input("Escolha uma opção: ").strip()
        if option == "0":
            print("Até mais!")
            return
        action = actions.get(option)
        if not action:
            print("Opção inválida.")
            continue
        try:
            action()
        except (APIError, ValueError) as error:
            print("Erro: {}".format(error))


if __name__ == "__main__":
    main()
