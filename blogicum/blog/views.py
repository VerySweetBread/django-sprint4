from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import ProfileForm
from .models import Category, Post

POSTS_PER_PAGE = 10


def published():
    return Q(is_published=True, category__is_published=True,
             pub_date__lte=timezone.now())


def post_page(request, posts):
    posts = posts.select_related('author', 'category', 'location')
    return Paginator(posts, POSTS_PER_PAGE).get_page(request.GET.get('page'))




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


def profile(request, username):
    owner = get_object_or_404(get_user_model(), username=username)
    posts = owner.posts.all()
    if owner != request.user:
        posts = posts.filter(published())
    return render(request, 'blog/profile.html', {
        'profile': owner, 'page_obj': post_page(request, posts),
    })


@login_required
def edit_profile(request):
    form = ProfileForm(request.POST if request.method == 'POST' else None,
                       instance=request.user)
    if form.is_valid():
        owner = form.save()
        return redirect('blog:profile', owner.username)
    return render(request, 'blog/user.html', {'form': form})
