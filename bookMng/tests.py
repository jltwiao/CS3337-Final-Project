from base64 import b64decode
from html.parser import HTMLParser
from tempfile import TemporaryDirectory
from urllib.parse import urlencode

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.templatetags.static import static
from django.test import TestCase
from django.urls import reverse

from .forms import BookForm
from .models import Book


class PageElements(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.elements = []
        self.feed(markup)

    def with_class(self, tag, class_name):
        return [
            attrs for element, attrs in self.elements
            if element == tag and class_name in attrs.get('class', '').split()
        ]

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


class BookDisplayTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.seller = get_user_model().objects.create_user(username='book_seller')

    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        settings = self.settings(MEDIA_ROOT=media.name)
        settings.enable()
        self.addCleanup(settings.disable)
        self.client.force_login(self.seller)

    def cover_upload(self):
        image = b64decode(
            'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8'
            '/x8AAwMCAO+aXFAAAAAASUVORK5CYII='
        )
        return SimpleUploadedFile('cover.png', image, content_type='image/png')

    def form_data(self, **changes):
        data = {
            'name': 'A Book About Reading',
            'author': 'Avery Author',
            'web': 'https://example.com/books/reading',
            'price': '24.50',
        }
        data.update(changes)
        return data

    def create_book(self, **changes):
        data = self.form_data()
        data.update(picture='bookEx/static/uploads/cover.png', username=self.seller)
        data.update(changes)
        return Book.objects.create(**data)

    def book_pages(self, book):
        return [
            reverse('displaybooks'),
            reverse('mybooks'),
            reverse('book_detail', args=[book.pk]),
            reverse('search_books') + '?' + urlencode({'q': book.name}),
        ]

    def test_post_book_saves_author_and_uploaded_cover(self):
        data = self.form_data()
        data['picture'] = self.cover_upload()
        response = self.client.post(reverse('postbook'), data)

        self.assertRedirects(response, '/postbook?submitted=True')
        book = Book.objects.get()
        self.assertEqual(book.author, 'Avery Author')
        self.assertEqual(book.username, self.seller)
        self.assertTrue(book.picture.storage.exists(book.picture.name))
        self.assertEqual(
            book.cover_url,
            static(book.picture.name.removeprefix('bookEx/static/')),
        )

    def test_new_books_require_author(self):
        form = BookForm(self.form_data(author=''), {'picture': self.cover_upload()})
        self.assertFalse(form.is_valid())
        self.assertIn('author', form.errors)

    def test_form_rejects_invalid_or_non_web_reference_links(self):
        for url in ['not a URL', 'javascript:alert(1)', 'ftp://example.com/book']:
            with self.subTest(url=url):
                form = BookForm(self.form_data(web=url), {'picture': self.cover_upload()})
                self.assertFalse(form.is_valid())
                self.assertIn('web', form.errors)

    def test_form_accepts_http_and_https_reference_links(self):
        for url in ['http://example.com/book', 'https://example.com/book']:
            with self.subTest(url=url):
                form = BookForm(self.form_data(web=url), {'picture': self.cover_upload()})
                self.assertTrue(form.is_valid(), form.errors)

    def test_cover_urls_handle_original_storage_and_missing_covers(self):
        book = self.create_book()
        self.assertEqual(book.cover_url, static('uploads/cover.png'))
        book.picture = ''
        self.assertEqual(book.cover_url, '')

    def test_reference_url_rejects_unsafe_or_invalid_stored_values(self):
        book = self.create_book()
        for url in ['', 'not a URL', 'javascript:alert(1)', 'ftp://example.com/book']:
            with self.subTest(url=url):
                book.web = url
                self.assertEqual(book.reference_url, '')
        for url in ['http://example.com/book', 'https://example.com/book']:
            with self.subTest(url=url):
                book.web = url
                self.assertEqual(book.reference_url, url)

    def test_all_book_pages_display_complete_information(self):
        book = self.create_book()
        for url in self.book_pages(book):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                for text in [book.name, book.author, '$24.50', self.seller.username, 'Seller', 'Author', 'Reference']:
                    self.assertContains(response, text)
                self.assertContains(response, str(book.publishdate.year))
                elements = PageElements(response.content.decode())
                covers = elements.with_class('img', 'book-picture')
                self.assertEqual(len(covers), 1)
                self.assertEqual(covers[0].get('src'), book.cover_url)
                self.assertIn(book.name, covers[0].get('alt', ''))
                references = elements.with_class('a', 'book-reference')
                self.assertEqual(len(references), 1)
                self.assertEqual(references[0].get('href'), book.web)
                self.assertEqual(references[0].get('target'), '_blank')
                self.assertTrue({'noopener', 'noreferrer'} <= set(references[0].get('rel', '').split()))

    def test_legacy_book_without_author_picture_or_link_still_displays(self):
        book = Book.objects.create(
            name='Legacy Book', price='10.00', picture='', web='', username=self.seller,
        )
        self.assertEqual(book.author, '')
        for url in self.book_pages(book):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'Legacy Book')
                self.assertContains(response, 'book-cover-placeholder')
                self.assertGreaterEqual(response.content.decode().count('Not provided'), 2)
                elements = PageElements(response.content.decode())
                self.assertEqual(elements.with_class('img', 'book-picture'), [])
                self.assertEqual(elements.with_class('a', 'book-reference'), [])

    def test_unsafe_stored_reference_link_is_not_rendered(self):
        book = self.create_book(web='javascript:alert(1)')
        for url in self.book_pages(book):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, 'javascript:')
                self.assertContains(response, 'Not provided')

    def test_empty_lists_preserve_their_full_table_structure(self):
        for route, colspan, message in [
            ('displaybooks', '7', 'No books have been posted yet.'),
            ('mybooks', '8', 'You have not posted any books yet.'),
        ]:
            with self.subTest(route=route):
                response = self.client.get(reverse(route))
                self.assertContains(response, message)
                self.assertContains(response, f'colspan="{colspan}"')

    def test_search_matches_title_author_and_seller_case_insensitively(self):
        book = self.create_book(name='Designing Databases', author='Morgan Writer')
        other_seller = get_user_model().objects.create_user(username='another_reader')
        unrelated = self.create_book(
            name='Unrelated Astronomy', author='Taylor Scholar', username=other_seller,
        )
        for query in ['daTABases', '  mOrGaN  ', 'BoOk_SeLlEr']:
            with self.subTest(query=query):
                response = self.client.get(reverse('search_books'), {'q': query})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(list(response.context['books']), [book])
                self.assertContains(response, book.name)
                self.assertNotContains(response, unrelated.name)
                self.assertContains(response, '1 result')

    def test_search_without_query_starts_without_results(self):
        book = self.create_book()
        response = self.client.get(reverse('search_books'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Search Books')
        self.assertEqual(list(response.context['books']), [])
        self.assertNotContains(response, book.name)
        self.assertNotContains(response, 'No books found.')

    def test_search_without_matches_shows_empty_result_count_and_message(self):
        self.create_book()
        response = self.client.get(reverse('search_books'), {'q': 'nonexistent subject'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['books']), [])
        self.assertContains(response, '0 results')
        self.assertContains(response, 'No books found.')
        self.assertContains(response, 'colspan="7"')

    def test_about_page_preserves_team_and_course_with_shared_navigation(self):
        response = self.client.get(reverse('aboutus'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'base.html')
        for text in [
            'Alberto Salmeron Ramirez', 'Jacob Gomez', 'Jianhao Huang',
            'Joshua Liao', 'Kenneth Li', 'Philip Guzman',
            'CS 3337', 'Cal State LA', 'Section 02', '2026', 'Professor Guo',
        ]:
            self.assertContains(response, text)
        elements = PageElements(response.content.decode())
        self.assertTrue(elements.with_class('nav', 'navbar'))
        self.assertEqual(elements.with_class('nav', 'sidebar'), [])
