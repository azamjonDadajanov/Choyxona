import django_filters

from .models import MenuItem


class MenuItemFilter(django_filters.FilterSet):
    category = django_filters.NumberFilter(field_name="category_id")
    is_available = django_filters.BooleanFilter()
    is_featured = django_filters.BooleanFilter()
    min_price = django_filters.NumberFilter(field_name="price", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="price", lookup_expr="lte")
    search = django_filters.CharFilter(method="filter_search")
    category_slug = django_filters.NumberFilter(field_name="category_id")

    class Meta:
        model = MenuItem
        fields = ["category", "is_available", "is_featured"]

    def filter_search(self, queryset, name, value):
        return queryset.filter(name__icontains=value) | queryset.filter(name_ru__icontains=value) | queryset.filter(
            description__icontains=value
        )
