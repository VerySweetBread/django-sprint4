"""Публичные страницы блога."""

from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .models import Category, Post


def _published_posts():
    return Post.objects.filter(
        is_published=True,
        category__is_published=True,
        pub_date__lte=timezone.now(),
    ).select_related('author', 'category', 'location')


def index(request):
    """Показать пять последних доступных публикаций."""
    return render(
        request, 'blog/index.html', {'post_list': _published_posts()[:5]}
    )


def post_detail(request, id):
    """Показать доступную публикацию или вернуть 404."""
    post = get_object_or_404(_published_posts(), pk=id)
    return render(request, 'blog/detail.html', {'post': post})


def category_posts(request, category_slug):
    """Показать публикации категории или вернуть 404 для скрытой категории."""
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True
    )
    return render(request, 'blog/category.html', {
        'category': category,
        'post_list': _published_posts().filter(category=category),
    })
