from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.views import redirect_to_login
from django.db.models import Avg, Count, Q
from django.http import Http404, HttpRequest, HttpResponse
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from django.views.generic.edit import CreateView

from .forms import BookCommentForm, BookForm, BookRatingForm
from .models import Book, BookRating
from .models import MainMenu
from .models import MessageThread, PrivateMessage


class Register(CreateView):
    template_name = 'registration/register.html'
    form_class = UserCreationForm
    success_url = reverse_lazy('register-success')

    def form_valid(self, form):
        form.save()
        return HttpResponseRedirect(self.success_url)


@login_required(login_url=reverse_lazy('login'))
def displaybooks(request):
    books = Book.objects.all()
    return render(request,
                  'bookMng/displaybooks.html',
                  {
                      'item_list': MainMenu.objects.all(),
                      'books': books
                  })


@login_required(login_url=reverse_lazy('login'))
def postbook(request):
    submitted = False
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            # form.save()
            book = form.save(commit=False)
            try:
                book.username = request.user
            except Exception:
                pass
            book.save()
            return HttpResponseRedirect('/postbook?submitted=True')
    else:
        form = BookForm()
        if 'submitted' in request.GET:
            submitted = True
    return render(request,
                  'bookMng/postbook.html',
                  {
                      'form': form,
                      'item_list': MainMenu.objects.all(),
                      'submitted': submitted
                  })


@login_required(login_url=reverse_lazy('login'))
def index(request):
    recent_books = Book.objects.select_related('username').order_by('-id')[:6]
    return render(request,
                  'bookMng/index.html',
                  {
                      'item_list': MainMenu.objects.all(),
                      'recent_books': recent_books,
                  })

@require_http_methods(['GET', 'HEAD', 'POST'])
def book_detail(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    if request.method == 'POST' and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path(), login_url=reverse_lazy('login'))

    user_rating = book.ratings.filter(user=request.user).first() if request.user.is_authenticated else None
    comment_form = BookCommentForm(prefix='comment')
    rating_form = BookRatingForm(prefix='rating', initial={'score': user_rating.score if user_rating else None})

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'comment':
            comment_form = BookCommentForm(request.POST, prefix='comment')
            if comment_form.is_valid():
                book.comments.create(user=request.user, body=comment_form.cleaned_data['body'])
                return redirect('book_detail', book_id=book.pk)
        elif action == 'rate':
            rating_form = BookRatingForm(request.POST, prefix='rating')
            if rating_form.is_valid():
                BookRating.objects.update_or_create(
                    book=book, user=request.user, defaults={'score': rating_form.cleaned_data['score']},
                )
                messages.success(request, 'Your rating has been saved.')
                return redirect('book_detail', book_id=book.pk)
        elif action in ('bookmark', 'unbookmark'):
            if action == 'bookmark':
                book.bookmarked_by.add(request.user)
            else:
                book.bookmarked_by.remove(request.user)
            return redirect('book_detail', book_id=book.pk)
        else:
            return HttpResponse('Unknown action.', status=400)

    return render(request, 'bookMng/book_detail.html', {
        'book': book,
        'comments': book.comments.select_related('user'),
        'rating_summary': book.ratings.aggregate(average=Avg('score'), count=Count('id')),
        'comment_form': comment_form,
        'rating_form': rating_form,
        'user_rating': user_rating,
        'is_bookmarked': request.user.is_authenticated and book.bookmarked_by.filter(pk=request.user.pk).exists(),
    }, status=400 if request.method == 'POST' else 200)


@login_required(login_url=reverse_lazy('login'))
@require_GET
def bookmarks(request):
    return render(request, 'bookMng/bookmarks.html', {
        'books': request.user.bookmarked_books.order_by('name', 'id'),
    })


@login_required(login_url=reverse_lazy('login'))
def mybooks(request):
    books = Book.objects.filter(username=request.user)
    return render(request,
                  'bookMng/mybooks.html',
                  {
                      'item_list': MainMenu.objects.all(),
                      'books': books
                  })


@login_required(login_url=reverse_lazy('login'))
@require_POST
def book_delete(request, book_id):
    book = get_object_or_404(Book, id=book_id)

    if book.username != request.user:
        raise Http404("Book not found.")

    book.delete()

    return render(request,
                  'bookMng/book_delete.html',
                  {
                      'item_list': MainMenu.objects.all(),
                  })


User = get_user_model()


@login_required
@require_GET
def inbox(request: HttpRequest) -> HttpResponse:
    threads = (
        MessageThread.objects
        .filter(Q(user1=request.user) | Q(user2=request.user))
        .prefetch_related("messages", "user1", "user2")
        .order_by("-updated_at")
    )

    thread_data = []
    for thread in threads:
        other_user = thread.other_user(request.user)
        latest_message = thread.latest_message()
        unread_count = thread.unread_count_for(request.user)
        thread_data.append(
            {
                "thread": thread,
                "other_user": other_user,
                "latest_message": latest_message,
                "unread_count": unread_count,
            }
        )

    context = {
        "thread_data": thread_data,
        'item_list': MainMenu.objects.all(),
    }
    return render(request, "bookMng/inbox.html", context)


@require_GET
def aboutus(request):
    return render(request,
                  'bookMng/aboutus.html',
                  {
                      'item_list': MainMenu.objects.all()
                  })


def search_books(request):
    query = request.GET.get('q', '').strip()
    books = Book.objects.none()

    if query:
        books = Book.objects.filter(
            Q(name__icontains=query) |
            Q(author__icontains=query) |
            Q(username__username__icontains=query)
        )

    return render(request,
                  'bookMng/search_book.html',
                  {
                      'item_list': MainMenu.objects.all(),
                      'books': books,
                      'query': query,
                  })


@login_required
@require_http_methods(["GET", "POST"])
def thread_detail(request: HttpRequest, thread_id: int) -> HttpResponse:
    thread = get_object_or_404(
        MessageThread.objects.select_related("user1", "user2"),
        pk=thread_id,
    )

    if not thread.has_participant(request.user):
        raise Http404("Message thread not found.")

    if request.method == "POST":
        body = request.POST.get("body", "").strip()
        if not body:
            messages.error(request, "Message body cannot be empty.")
            return redirect("thread_detail", thread_id=thread.id)

        recipient = thread.other_user(request.user)
        PrivateMessage.objects.create(
            thread=thread,
            sender=request.user,
            recipient=recipient,
            body=body,
        )
        thread.save(update_fields=["updated_at"])
        messages.success(request, "Message sent.")
        return redirect("thread_detail", thread_id=thread.id)

    thread_messages = thread.messages.select_related("sender", "recipient").all()

    unread_messages = thread_messages.filter(recipient=request.user, is_read=False)
    for msg in unread_messages:
        msg.mark_as_read()

    context = {
        "thread": thread,
        "other_user": thread.other_user(request.user),
        "thread_messages": thread_messages,
        'item_list': MainMenu.objects.all(),
    }
    return render(request, "bookMng/thread.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def compose_message(request: HttpRequest) -> HttpResponse:
    user_id = request.GET.get("user_id") or request.POST.get("user_id")
    selected_user = None

    if user_id:
        selected_user = get_object_or_404(User, pk=user_id)
        if selected_user == request.user:
            messages.error(request, "You cannot send a message to yourself.")
            return redirect("inbox")

    available_users = User.objects.exclude(pk=request.user.pk).order_by("username")

    if request.method == "POST":
        body = request.POST.get("body", "").strip()
        target_user_id = request.POST.get("user_id")

        if not target_user_id:
            messages.error(request, "Please choose a recipient.")
            return render(
                request,
                "bookMng/compose.html",
                {
                    "available_users": available_users,
                    "selected_user": selected_user,
                },
            )

        recipient = get_object_or_404(User, pk=target_user_id)

        if recipient == request.user:
            messages.error(request, "You cannot send a message to yourself.")
            return redirect("compose_message")

        if not body:
            messages.error(request, "Message body cannot be empty.")
            return render(
                request,
                "bookMng/compose.html",
                {
                    "available_users": available_users,
                    "selected_user": recipient,
                },
            )

        thread = MessageThread.get_or_create_thread(request.user, recipient)
        PrivateMessage.objects.create(
            thread=thread,
            sender=request.user,
            recipient=recipient,
            body=body,
        )
        thread.save(update_fields=["updated_at"])

        messages.success(request, f"Message sent to {recipient.username}.")
        return redirect("thread_detail", thread_id=thread.id)

    context = {
        "available_users": available_users,
        "selected_user": selected_user,
        'item_list': MainMenu.objects.all(),
    }
    return render(request, "bookMng/compose.html", context)


@login_required
@require_POST
def mark_thread_read(request: HttpRequest, thread_id: int) -> HttpResponse:
    thread = get_object_or_404(MessageThread, pk=thread_id)

    if not thread.has_participant(request.user):
        raise Http404("Message thread not found.")

    unread_messages = thread.messages.filter(recipient=request.user, is_read=False)
    for msg in unread_messages:
        msg.mark_as_read()

    return redirect("thread_detail", thread_id=thread.id)
    messages.success(request, "Thread marked as read.")
