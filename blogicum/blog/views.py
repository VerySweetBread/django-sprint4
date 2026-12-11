from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post

POSTS_PER_PAGE = 10


def published():
    return Q(is_published=True, category__is_published=True,
             pub_date__lte=timezone.now())


def post_page(request, posts):
    posts = posts.select_related('author', 'category', 'location').annotate(
        comment_count=Count('comments')
    ).order_by('-pub_date', '-pk')
    return Paginator(posts, POSTS_PER_PAGE).get_page(request.GET.get('page'))


def index(request):
    posts = Post.objects.filter(published())
    return render(request, 'blog/index.html', {
        'page_obj': post_page(request, posts),
    })


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True,
    )
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': post_page(request, category.posts.filter(published())),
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


def visible_post(request, post_id):
    visibility = published()
    if request.user.is_authenticated:
        visibility |= Q(author=request.user)
    return get_object_or_404(
        Post.objects.select_related('author', 'category', 'location'),
        visibility, pk=post_id,
    )


def render_detail(request, post, form):
    return render(request, 'blog/detail.html', {
        'post': post, 'form': form,
        'comments': post.comments.select_related('author'),
    })


def post_detail(request, post_id):
    post = visible_post(request, post_id)
    return render_detail(request, post, CommentForm())


@login_required
def post_form(request, post_id=None):
    post = (get_object_or_404(Post, pk=post_id) if post_id is not None
            else Post(author=request.user))
    if post.author_id != request.user.pk:
        return redirect('blog:post_detail', post.pk)
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES, instance=post)
    else:
        form = PostForm(instance=post)
    if form.is_valid():
        form.save()
        if post_id is None:
            return redirect('blog:profile', request.user.username)
        return redirect('blog:post_detail', post.pk)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author_id != request.user.pk:
        return redirect('blog:post_detail', post.pk)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', request.user.username)
    return render(request, 'blog/create.html', {
        'form': PostForm(instance=post),
    })


@login_required
@require_POST
def add_comment(request, post_id):
    post = visible_post(request, post_id)
    form = CommentForm(request.POST, instance=Comment(
        post=post, author=request.user,
    ))
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id)
    return render_detail(request, post, form)


def own_comment(request, post_id, comment_id):
    return get_object_or_404(Comment, pk=comment_id, post_id=post_id,
                             author=request.user)


@login_required
def edit_comment(request, post_id, comment_id):
    comment = own_comment(request, post_id, comment_id)
    form = CommentForm(request.POST if request.method == 'POST' else None,
                       instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id)
    return render(request, 'blog/comment.html', {
        'comment': comment, 'form': form,
    })


@login_required
def delete_comment(request, post_id, comment_id):
    comment = own_comment(request, post_id, comment_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id)
    return render(request, 'blog/comment.html', {'comment': comment})
