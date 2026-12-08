*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Reset Todos

*** Test Cases ***
Export All References As BibTeX
    Go To Create Page
    Fill Export Book Reference Form
    Submit Form
    Go To Export Page
    Exported BibTeX Should Contain Book Details

*** Keywords ***
Fill Export Book Reference Form
    Select Options By  id=reference_type  text  ${BOOK_TYPE}
    Fill In Form  name  ${BOOK_TITLE}
    Fill In Form  author  ${BOOK_AUTHOR}
    Fill In Form  publish_year  ${BOOK_YEAR}
    Fill In Form  publisher  ${BOOK_PUBLISHER}

Exported BibTeX Should Contain Book Details
    Wait For Elements State  id=all-bibtex  visible
    ${bibtex}=  Get Text  id=all-bibtex
    Should Contain  ${bibtex}  @book
    Should Contain  ${bibtex}  title = {${BOOK_TITLE}}
    Should Contain  ${bibtex}  author = {${BOOK_AUTHOR}}
    Should Contain  ${bibtex}  year = {${BOOK_YEAR}}
    Should Contain  ${bibtex}  publisher = {${BOOK_PUBLISHER}}
    Wait For Elements State  id=copy-all  visible
    Wait For Elements State  nav.site-nav a[href="/"]  visible
