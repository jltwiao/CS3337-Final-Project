from django.core.validators import URLValidator
from django.forms import ClearableFileInput, ModelForm, URLField

from .models import Book


class BookForm(ModelForm):
    web = URLField(
        label='Reference link',
        max_length=300,
        validators=[URLValidator(schemes=['http', 'https'])],
        help_text='Link to a publisher, bookstore, or other page about this book (HTTP or HTTPS).',
    )

    class Meta:
        model = Book
        fields = [
            'name',
            'author',
            'web',
            'price',
            'picture',
        ]
        labels = {
            'name': 'Book title',
            'price': 'Price (USD)',
            'picture': 'Book cover',
        }
        widgets = {
            'picture': ClearableFileInput(attrs={'accept': 'image/*'}),
        }
