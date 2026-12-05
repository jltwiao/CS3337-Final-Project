from django import forms
from django.core.validators import URLValidator
from django.forms import ClearableFileInput, ModelForm, URLField

from .models import Book, BookComment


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


class BookCommentForm(ModelForm):
    class Meta:
        model = BookComment
        fields = ['body']
        labels = {'body': 'Your comment'}
        widgets = {'body': forms.Textarea(attrs={'rows': 3})}


class BookRatingForm(forms.Form):
    score = forms.TypedChoiceField(
        label='Your rating',
        choices=[(score, f'{score} out of 5 stars') for score in range(1, 6)],
        coerce=int,
        widget=forms.RadioSelect(attrs={
            'class': 'visually-hidden',
            'aria-describedby': 'rating-help rating-errors',
        }),
    )
