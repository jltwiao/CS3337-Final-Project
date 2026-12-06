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


class BookEditForm(BookForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['picture'].required = False
        self.fields['picture'].label = 'Book cover (leave empty to keep the current one)'


class CatalogueFilterForm(forms.Form):

    RATING_CHOICES = [
        ('', 'Any rating'),
        ('4', '4★ and up'),
        ('3', '3★ and up'),
        ('2', '2★ and up'),
    ]

    min_price = forms.DecimalField(
        required=False, min_value=0, max_digits=8, decimal_places=2, label='Min price',
        widget=forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'placeholder': 'Min $'}),
    )
    max_price = forms.DecimalField(
        required=False, min_value=0, max_digits=8, decimal_places=2, label='Max price',
        widget=forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'placeholder': 'Max $'}),
    )
    min_rating = forms.ChoiceField(required=False, choices=RATING_CHOICES, label='Rating')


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
