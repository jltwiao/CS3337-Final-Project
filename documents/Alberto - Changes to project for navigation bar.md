Base.html completely changed, replace file
In `models.py`, MainMenu changed to this:

```python
class MainMenu(models.Model):
    item = models.CharField(max_length=300, unique=True)
    link = models.CharField(max_length=300, unique=True)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['position', 'id']

    def __str__(self):
        return self.item
```

In `admin.py`, replace this:

```python
admin.site.register(MainMenu)
```

with:

```python
@admin.register(MainMenu)
class MainMenuAdmin(admin.ModelAdmin):
    list_display = ("item", "link", "position")
    list_editable = ("position",)
    ordering = ("position", "id")

```

Add this to bottom of `main.css`:

```css
/* Navigation links */
.navbar .main-navigation a {
    display: block;
    color: #ced4da;
    text-decoration: none;
    padding: 10px 14px;
    border-radius: 6px;
    font-weight: 500;
    white-space: nowrap;
    transition: background-color 0.2s ease, color 0.2s ease;
}

/* Navigation hover effect */
.navbar .main-navigation a:hover,
.navbar .main-navigation a:focus-visible {
    background-color: #495057;
    color: #ffffff;
}

/* Currently selected navigation link */
.navbar .main-navigation a.active {
    background-color: #495057;
    color: #ffffff;
    box-shadow: inset 0 -3px 0 #0d6efd;
}

/* Separate navigation links from account controls */
@media (min-width: 1200px) {
    .account-navigation {
        border-left: 1px solid #495057;
    }
}
```

Editted all of `index.html`, replace file

Create `context_processors.py` and add (I included this file, you can just drop it in):

```python
from .models import MainMenu


def navigation_menu(request):
    return {
        'item_list': MainMenu.objects.all()
    }
```

In bookEx/settings.py change the Templates section to:

```python
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [os.path.join(BASE_DIR, 'bookEx/templates')],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "bookMng.context_processors.navigation_menu",
            ],
        },
    },
]
```

In each html file, if it contains this block of code, delete it:

```html
{% block sidenav %}
{% for item in item_list %}
<li>
    <a href="{{ item.link }}">{{ item.item }}</a>
</li>
{% endfor %}
{% endblock sidenav %}

```