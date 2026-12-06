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
from .models import Book, BookComment, BookRating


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

    def test_all_book_paeges_display_complete_information(self):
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

    def test_empty_lists_offer_a_clear_next_step(self):
        for route, message in [
            ('displaybooks', 'No books have been posted yet.'),
            ('mybooks', 'You have not posted any books yet.'),
        ]:
            with self.subTest(route=route):
                response = self.client.get(reverse(route))
                self.assertContains(response, message)
                self.assertContains(response, 'Share a book')
                self.assertNotContains(response, '<table')

    def test_book_collections_link_to_details_and_preserve_owner_delete_form(self):
        book = self.create_book()
        for route in ['displaybooks', 'mybooks', 'search_books']:
            with self.subTest(route=route):
                response = self.client.get(reverse(route), {'q': book.name})
                self.assertNotContains(response, '<table')
                self.assertContains(response, 'class="book-list"')
                self.assertContains(response, f'href="{reverse("book_detail", args=[book.pk])}"')
        response = self.client.get(reverse('mybooks'))
        self.assertContains(response, f'action="{reverse("book_delete", args=[book.pk])}"')
        self.assertContains(response, 'name="csrfmiddlewaretoken"')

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
        self.assertNotContains(response, '<table')
        self.assertContains(response, 'Clear search')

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


class BookInteractionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.seller = get_user_model().objects.create_user(username='rating_seller')
        cls.reader = get_user_model().objects.create_user(username='rating_reader')
        cls.book = Book.objects.create(
            name='A Book Worth Discussing', author='Morgan Writer', price='18.50',
            picture='', web='', username=cls.seller,
        )
        cls.url = reverse('book_detail', args=[cls.book.pk])

    def setUp(self):
        self.client.force_login(self.reader)

    def test_detail_exposes_five_labelled_native_rating_choices(self):
        response = self.client.get(self.url)
        self.assertNotContains(response, '<table')
        self.assertContains(response, 'No ratings yet.')
        self.assertContains(response, f'?user_id={self.seller.pk}')
        elements = PageElements(response.content.decode()).elements
        choices = [attrs for tag, attrs in elements if tag == 'input' and attrs.get('name') == 'rating-score']
        self.assertEqual([choice['value'] for choice in choices], ['1', '2', '3', '4', '5'])
        labels = {attrs.get('for') for tag, attrs in elements if tag == 'label'}
        for choice in choices:
            self.assertEqual(choice['type'], 'radio')
            self.assertIn(choice['id'], labels)
            self.assertIn('rating-help', choice.get('aria-describedby', ''))

    def test_rating_can_only_be_submitted_once_per_reader(self):
        response = self.client.post(self.url, {'action': 'rate', 'rating-score': 2}, follow=True)
        self.assertRedirects(response, self.url)
        self.assertContains(response, 'Your rating has been saved.')
        self.assertContains(response, 'Your rating:')
        self.assertNotContains(response, 'name="rating-score"')

        response = self.client.post(self.url, {'action': 'rate', 'rating-score': 5}, follow=True)
        self.assertContains(response, 'You have already rated this book.')
        self.assertEqual(BookRating.objects.filter(book=self.book, user=self.reader).count(), 1)
        self.assertEqual(BookRating.objects.get(book=self.book, user=self.reader).score, 2)

    def test_invalid_rating_leaves_saved_rating_and_comments_intact(self):
        BookRating.objects.create(book=self.book, user=self.reader, score=4)
        BookComment.objects.create(book=self.book, user=self.seller, body='A helpful reference.')
        for score in ['', '0', '6', 'not-a-number']:
            with self.subTest(score=score):
                response = self.client.post(self.url, {'action': 'rate', 'rating-score': score})
                self.assertEqual(response.status_code, 400)
                self.assertIn('score', response.context['rating_form'].errors)
                self.assertEqual(BookRating.objects.get(book=self.book, user=self.reader).score, 4)
                self.assertContains(response, 'A helpful reference.', status_code=400)

    def test_another_readers_rating_is_not_selected_as_your_rating(self):
        BookRating.objects.create(book=self.book, user=self.seller, score=5)
        response = self.client.get(self.url)
        self.assertIsNone(response.context['rating_form']['score'].value())
        self.assertContains(response, 'Save Rating')
        self.assertNotContains(response, 'Your saved rating:')

    def test_bookmark_and_comment_forms_still_work(self):
        self.assertRedirects(self.client.post(self.url, {'action': 'bookmark'}), self.url)
        self.assertTrue(self.book.bookmarked_by.filter(pk=self.reader.pk).exists())
        self.assertRedirects(self.client.post(self.url, {'action': 'unbookmark'}), self.url)
        self.assertFalse(self.book.bookmarked_by.filter(pk=self.reader.pk).exists())
        response = self.client.post(self.url, {
            'action': 'comment', 'comment-body': 'A useful book. <script>unsafe()</script>',
        }, follow=True)
        self.assertContains(response, '&lt;script&gt;unsafe()&lt;/script&gt;')
        self.assertNotContains(response, '<script>unsafe()</script>')
        self.assertEqual(self.book.comments.get().user, self.reader)

    def test_guest_can_read_detail_and_is_prompted_to_log_in_to_rate(self):
        self.client.logout()
        response = self.client.get(self.url)
        self.assertContains(response, 'Log in to rate this book')
        self.assertNotContains(response, 'name="rating-score"')
        response = self.client.post(self.url, {'action': 'rate', 'rating-score': 5})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse('login') + '?next='))
        self.assertFalse(BookRating.objects.exists())


class CatalogueFeatureTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.owner = User.objects.create_user(username='owner')
        cls.other = User.objects.create_user(username='other')

    def setUp(self):
        self.client.force_login(self.owner)

    def make(self, name, price='10.00', user=None, **extra):
        return Book.objects.create(
            name=name, author='Some Author', price=price, picture='', web='',
            username=user or self.owner, **extra,
        )

    # --- star ratings on cards ---
    def test_cards_show_average_and_count_or_no_ratings(self):
        rated = self.make('Rated Book')
        self.make('Unrated Book')
        BookRating.objects.create(book=rated, user=self.owner, score=4)
        BookRating.objects.create(book=rated, user=self.other, score=5)
        response = self.client.get(reverse('displaybooks'))
        self.assertContains(response, '★ 4.5 (2)')
        self.assertContains(response, 'No ratings yet')

    def test_owner_can_edit_without_new_cover_and_posted_date_is_kept(self):
        book = self.make('Typo Bok', price='10.00')
        Book.objects.filter(pk=book.pk).update(publishdate='2020-01-01')
        response = self.client.post(reverse('book_edit', args=[book.pk]), {
            'name': 'Typo Book', 'author': 'Some Author',
            'web': 'https://example.com/b', 'price': '12.00',
        })
        self.assertRedirects(response, reverse('mybooks'))
        book.refresh_from_db()
        self.assertEqual(book.name, 'Typo Book')
        self.assertEqual(str(book.price), '12.00')
        self.assertEqual(str(book.publishdate), '2020-01-01')

    def test_edit_form_prefills_and_is_owner_only(self):
        book = self.make('Mine')
        response = self.client.get(reverse('book_edit', args=[book.pk]))
        self.assertContains(response, 'value="Mine"')
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse('book_edit', args=[book.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('book_edit', args=[book.pk]), {
            'name': 'Hijacked', 'author': 'x', 'web': 'https://example.com', 'price': '1',
        }).status_code, 404)
        book.refresh_from_db()
        self.assertEqual(book.name, 'Mine')

    def test_my_books_shows_edit_and_sold_controls(self):
        book = self.make('Mine')
        response = self.client.get(reverse('mybooks'))
        self.assertContains(response, reverse('book_edit', args=[book.pk]))
        self.assertContains(response, reverse('book_toggle_sold', args=[book.pk]))

    # --- filters ---
    def test_price_and_rating_filters(self):
        cheap = self.make('Cheap', price='5.00')
        mid = self.make('Mid', price='15.00')
        dear = self.make('Dear', price='50.00')
        BookRating.objects.create(book=cheap, user=self.other, score=5)
        BookRating.objects.create(book=mid, user=self.other, score=3)
        url = reverse('displaybooks')

        def names(**params):
            return {b.name for b in self.client.get(url, params).context['books']}

        self.assertEqual(names(), {'Cheap', 'Mid', 'Dear'})
        self.assertEqual(names(min_price='10'), {'Mid', 'Dear'})
        self.assertEqual(names(max_price='15'), {'Cheap', 'Mid'})
        self.assertEqual(names(min_price='10', max_price='20'), {'Mid'})
        self.assertEqual(names(min_rating='4'), {'Cheap'})
        self.assertEqual(names(min_rating='3'), {'Cheap', 'Mid'})
        self.assertEqual(names(min_price='abc', min_rating='99'), {'Cheap', 'Mid', 'Dear'})

    def test_filters_with_no_matches_keep_the_form_so_they_can_be_cleared(self):
        self.make('Cheap', price='5.00')
        response = self.client.get(reverse('displaybooks'), {'min_price': '100'})
        self.assertContains(response, 'No books match these filters.')
        self.assertContains(response, 'Clear filters')

    # --- sold ---
    def test_toggle_sold_hides_book_from_browse_and_search_but_not_my_books(self):
        book = self.make('Findable Book')
        response = self.client.post(reverse('book_toggle_sold', args=[book.pk]))
        self.assertRedirects(response, reverse('mybooks'))
        book.refresh_from_db()
        self.assertTrue(book.is_sold)
        self.assertNotContains(self.client.get(reverse('displaybooks')), 'Findable Book')
        self.assertNotContains(self.client.get(reverse('search_books'), {'q': 'Findable'}), 'Findable Book')
        mine = self.client.get(reverse('mybooks'))
        self.assertContains(mine, 'Findable Book')
        self.assertContains(mine, 'Sold')
        self.client.post(reverse('book_toggle_sold', args=[book.pk]))
        book.refresh_from_db()
        self.assertFalse(book.is_sold)
        self.assertContains(self.client.get(reverse('displaybooks')), 'Findable Book')

    def test_only_owner_can_toggle_sold_and_it_requires_post(self):
        book = self.make('Mine')
        self.assertEqual(self.client.get(reverse('book_toggle_sold', args=[book.pk])).status_code, 405)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(reverse('book_toggle_sold', args=[book.pk])).status_code, 404)
        book.refresh_from_db()
        self.assertFalse(book.is_sold)

    # --- pagination ---
    def test_browse_paginates_ten_per_page_and_keeps_sort_and_filters(self):
        for i in range(23):
            self.make(f'Book {i:02d}', price='10.00')
        url = reverse('displaybooks')
        first = self.client.get(url, {'sort': 'title_az', 'min_price': '5'})
        self.assertEqual(len(first.context['books']), 10)
        self.assertEqual(first.context['total_count'], 23)
        self.assertContains(first, 'Page 1 of 3')
        self.assertContains(first, 'sort=title_az')
        self.assertContains(first, 'page=2')
        self.assertContains(first, 'min_price=5')
        third = self.client.get(url, {'sort': 'title_az', 'page': 3})
        self.assertEqual([b.name for b in third.context['books']], ['Book 20', 'Book 21', 'Book 22'])
        self.assertEqual(self.client.get(url, {'page': 999}).context['books'].number, 3)
        self.assertEqual(self.client.get(url, {'page': 'x'}).context['books'].number, 1)

    def test_search_pagination_keeps_query(self):
        for i in range(12):
            self.make(f'Python Guide {i}')
        response = self.client.get(reverse('search_books'), {'q': 'Python'})
        self.assertEqual(len(response.context['books']), 10)
        self.assertContains(response, 'q=Python')
        self.assertContains(response, '12 results')
        self.assertEqual(len(self.client.get(reverse('search_books'), {'q': 'Python', 'page': 2}).context['books']), 2)
