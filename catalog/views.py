"""본사 화면: 홈과 상품 목록. 상품 상세·회원 등급·장바구니·주문 화면은 shop_views.py에 있다."""

from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, render

from .models import Category, Product, Review, Stock, Store


def category_nav():
    """종류 필터에 보여 줄 종류와 판매 중인 상품 수(쿼리 1번)."""
    return Category.objects.annotate(active_count=Count("products", filter=Q(products__is_active=True))).order_by(
        "display_order"
    )


def home(request):
    context = {
        "product_count": Product.objects.filter(is_active=True).count(),
        "store_count": Store.objects.count(),
        "open_store_count": Store.objects.filter(is_open=True).count(),
        "review_count": Review.objects.count(),
        "categories": category_nav(),
    }
    return render(request, "catalog/home.html", context)


def product_rows(products):
    """목록의 상품마다 재료 · 재고 · 별점을 쿼리 3번으로 한꺼번에 읽어 화면에 보일 값으로 만든다.

    R3 · R4 · R5는 models.py(Product.ingredient_names · stock_total · rating_summary)와 같은 규칙이다.
    한쪽을 고치면 다른 쪽도 고친다. 값은 요청마다 새로 읽고 요청 사이에 남기지 않는다(R7 · 제약 2).
    """
    ingredients = defaultdict(list)
    for product_id, name in Product.ingredients.through.objects.filter(product__in=products).values_list(
        "product_id", "ingredient__name"
    ):
        ingredients[product_id].append(name)

    stock = defaultdict(int)  # 영업 중인 매장의 수량만 더한다(R4)
    for product_id, quantity in Stock.objects.filter(store__is_open=True, product__in=products).values_list(
        "product_id", "quantity"
    ):
        stock[product_id] += quantity

    ratings = defaultdict(list)  # 숨김 리뷰는 뺀다(R5)
    for product_id, rating in Review.objects.filter(is_hidden=False, product__in=products).values_list(
        "product_id", "rating"
    ):
        ratings[product_id].append(rating)

    rows = []
    for product in products:
        names = sorted(ingredients[product.pk])
        if len(names) <= 3:
            ingredient_names = ", ".join(names)
        else:
            ingredient_names = f"{', '.join(names[:3])} 외 {len(names) - 3}개"
        given = ratings[product.pk]
        if given:
            average = (Decimal(sum(given)) / Decimal(len(given))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
            rating_summary = f"{average} ({len(given)})"
        else:
            rating_summary = "리뷰 없음"
        rows.append(
            {
                "slug": product.slug,
                "name": product.name,
                "price": product.price,
                "category": product.category,
                "ingredient_names": ingredient_names,
                "stock_total": stock[product.pk],
                "rating_summary": rating_summary,
            }
        )
    return rows


def product_list(request):
    """본사 상품 목록. ?category=<slug>로 종류를 고른다. 판매 중지 상품은 보여 주지 않는다(R1)."""
    products = Product.objects.filter(is_active=True).select_related("category").order_by("category__display_order", "name")
    selected = None
    slug = request.GET.get("category")
    if slug:
        selected = get_object_or_404(Category, slug=slug)
        products = products.filter(category=selected)
    context = {
        "products": product_rows(products),
        "categories": category_nav(),
        "selected": selected,
    }
    return render(request, "catalog/product_list.html", context)
