*** Settings ***
Library  OperatingSystem
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Reset Todos

*** Test Cases ***
Export All References As BibTeX
    Go To Create Page
    Fill Export Book Reference Form
    Submit Form
    Go To Create Page
    Select Options By  id=reference_type  text  Article
    Fill In Form  name  ${ARTICLE_TITLE}
    Fill In Form  author  ${ARTICLE_AUTHOR}
    Fill In Form  publish_year  ${ARTICLE_YEAR}
    Fill In Form  journal  ACM Transactions
    Submit Form
    Go To Export Page
    Exported BibTeX Should Contain Book Details
    Download Selected BibTeX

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
    Wait For Elements State  id=download-selected  visible
    Wait For Elements State  nav.site-nav a[href="/"]  visible

Download Selected BibTeX
    Uncheck Checkbox  id=reference-2
    ${download_promise}=  Promise To Wait For Download  ${TEMPDIR}${/}selected-references.bib
    Click  id=download-selected
    ${download}=  Wait For  ${download_promise}
    Should Contain  ${download.suggestedFilename}  selected-references-
    Should Contain  ${download.suggestedFilename}  .bib
    File Should Exist  ${download.saveAs}
    ${downloaded_bibtex}=  Get File  ${download.saveAs}
    Should Contain  ${downloaded_bibtex}  ${BOOK_TITLE}
    Should Not Contain  ${downloaded_bibtex}  ${ARTICLE_TITLE}
    Remove File  ${download.saveAs}
