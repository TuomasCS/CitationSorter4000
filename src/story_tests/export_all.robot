*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Reset Todos

*** Variables ***
${EXPORT_BOOK_TITLE}       Clean Code
${EXPORT_BOOK_AUTHOR}      Robert C. Martin
${EXPORT_BOOK_YEAR}        2008
${EXPORT_BOOK_PUBLISHER}   Prentice Hall

*** Test Cases ***
Export All References As BibTeX
    Go To Create Page
    Fill Export Book Reference Form
    Submit Export Reference Form
    Go To Export Page
    Exported BibTeX Should Contain Book Details

*** Keywords ***
Fill Export Book Reference Form
    Select Options By  id=reference_type  text  Book
    Fill Text  input[name="name"]  ${EXPORT_BOOK_TITLE}
    Fill Text  input[name="author"]  ${EXPORT_BOOK_AUTHOR}
    Fill Text  input[name="publish_year"]  ${EXPORT_BOOK_YEAR}
    Fill Text  input[name="publisher"]  ${EXPORT_BOOK_PUBLISHER}

Submit Export Reference Form
    Click  button[type="submit"]
    Wait For Load State  networkidle

Exported BibTeX Should Contain Book Details
    Wait For Elements State  id=all-bibtex  visible
    ${bibtex}=  Get Text  id=all-bibtex
    Should Contain  ${bibtex}  @book
    Should Contain  ${bibtex}  title = {${EXPORT_BOOK_TITLE}}
    Should Contain  ${bibtex}  author = {${EXPORT_BOOK_AUTHOR}}
    Should Contain  ${bibtex}  year = {${EXPORT_BOOK_YEAR}}
    Should Contain  ${bibtex}  publisher = {${EXPORT_BOOK_PUBLISHER}}
    Wait For Elements State  id=copy-all  visible
    Wait For Elements State  nav.site-nav a[href="/"]  visible
