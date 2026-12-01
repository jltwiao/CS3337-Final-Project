#1) `bookMng/urls.py` -> add 
```python
    path('aboutus', views.aboutus, name='aboutus'),
    path('search', views.search_books, name='search_books'),
```
#2) `bookMng` -> `views.py` add 
```python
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
            Q(username__username__icontains=query)
        )

    return render(request,
                  'bookMng/search_book.html',
                  {
                      'item_list': MainMenu.objects.all(),
                      'books': books,
                      'query': query,
                  })
```

#3) `localhost/admin` add new menu

Item: Search Books
Link: /search

#4) add new menu

Item: About Us
Link: /aboutus

#5) `bookMng` -> create new html called `aboutus.html`
```html
{% extends "base.html" %}
{% load static %}

{% block sidenav %}
   {% for item in item_list %}
      <li>
        <a href="{{ item.link }}">  {{ item.item }} </a>
      </li>
   {% endfor %}
{% endblock sidenav %}

{% block content %}
  <h2>About Us</h2>
   <br>
    <h3>Our Project</h3>
    <p>
      Book Market is a web application built for CS 3337 at Cal State LA.
      It lets users post books for sale, browse listings from other users,
      search by title or seller, and send private messages to each other.
    </p>
<br>
    <h3>Features</h3>
    <ul>
      <li>User registration, login, and logout</li>
      <li>Post a book with a title, price, and picture</li>
      <li>Browse all books and view details for each one</li>
      <li>Search books by name or username</li>
      <li>Manage your own listings from My Books</li>
      <li>Private messaging between users with an inbox</li>
    </ul>
<br>
    <h3>Technologies Used</h3>
    <ul>
      <li>Python & Django</li>
      <li>HTML, CSS</li>
    </ul>
<br>
    <h3>Meet the Team</h3>
    <table class="professional-table">
      <thead>
        <tr class="table-title-row"><th colspan="1">Team Members</th></tr>
      </thead>
       <tbody>
        <tr><td>Alberto Salmeron Ramirez</td></tr>
        <tr><td>Jacob Gomez</td></tr>
        <tr><td>Jianhao Huang</td></tr>
        <tr><td>Joshua Liao</td></tr>
        <tr><td>Kenneth Li</td></tr>
        <tr><td>Philip Guzman</td></tr>
      </tbody>
    </table>
<br>
    <h3>Course Info</h3>
    <p>CS 3337 | Section 02 | 2026 | Professor Guo</p>

{% endblock content %}
```

#6) `bookMng` create new template -> s`earch_book.html`
```html
{% extends 'base.html' %}

{% block sidenav %}
   {% for item in item_list %}
      <li>
        <a href="{{ item.link }}">  {{ item.item }} </a>
      </li>
   {% endfor %}
{% endblock sidenav %}

{% block content %}
<h2>Search Books</h2>

<form method="get" action="{% url 'search_books' %}" class="mb-3">
  <input type="text" name="q" value="{{ query }}" placeholder="Search for book" class="form-control">
  <button type="submit" class="btn btn-primary mt-2">Search</button>
</form>

{% if query %}
  <p>{{ books|length }} result{{ books|length|pluralize }} for "{{ query }}"</p>

  {% for b in books %}
    <div>
      <img src="{{ b.pic_path }}" width="100" alt="{{ b.name }}">
      <a href="{% url 'book_detail' b.id %}">{{ b.name }}</a>
    </div>
  {% empty %}
    <p>No books found.</p>
  {% endfor %}
{% endif %}

{% endblock %}
```