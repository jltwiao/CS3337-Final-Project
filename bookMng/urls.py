from django.urls import path

from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('inbox', views.inbox, name="inbox"),
    path('postbook', views.postbook, name='postbook'),
    path('displaybooks', views.displaybooks, name='displaybooks'),
    path('book_detail/<int:book_id>', views.book_detail, name='book_detail'),
    path('bookmarks', views.bookmarks, name='bookmarks'),
    path('mybooks', views.mybooks, name='mybooks'),
    path('book_delete/<int:book_id>', views.book_delete, name='book_delete'),
    path('book_edit/<int:book_id>', views.book_edit, name='book_edit'),
    path('book_sold/<int:book_id>', views.book_toggle_sold, name='book_toggle_sold'),
    path("inbox/", views.inbox, name="inbox"),
    path("compose/", views.compose_message, name="compose_message"),
    path("thread/<int:thread_id>/", views.thread_detail, name="thread_detail"),
    path("thread/<int:thread_id>/mark-read/", views.mark_thread_read, name="mark_thread_read"),
    path('aboutus', views.aboutus, name='aboutus'),
    path('searchbooks', views.search_books, name='search_books'),

]

