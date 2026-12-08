*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Reset Todos

*** Test Cases ***
All Three References Are Exported Initially
    Add All References
    Exported BibTeX Should Contain All References

Deselecting One Reference Excludes It From Export
    Add All References
    Uncheck Checkbox  id=reference-2

    ${selected_bibtex}=  Get Text  id=all-bibtex
    Should Contain  ${selected_bibtex}  ${BOOK_TITLE}
    Should Contain  ${selected_bibtex}  ${DOI_REFERENCE_TITLE}
    Should Not Contain  ${selected_bibtex}  ${ARTICLE_TITLE}

Deselecting All References Produces Empty BibTeX
    Add All References
    Uncheck Checkbox  id=reference-1
    Uncheck Checkbox  id=reference-2
    Uncheck Checkbox  id=reference-3

    ${empty_bibtex}=  Get Text  id=all-bibtex
    Should Be Empty  ${empty_bibtex}

Select All Restores All References
    Add All References
    Uncheck Checkbox  id=reference-1
    Uncheck Checkbox  id=reference-3

    Check Checkbox  id=select-all
    Exported BibTeX Should Contain All References

*** Keywords ***
Add All References
    Add Book Reference
    Add Article Reference
    Add DOI Reference
    Go To Export Page

Exported BibTeX Should Contain All References
    ${bibtex}=  Get Text  id=all-bibtex
    Should Contain  ${bibtex}  @book
    Should Contain  ${bibtex}  ${BOOK_TITLE}
    Should Contain  ${bibtex}  ${ARTICLE_TITLE}
    Should Contain  ${bibtex}  ${DOI_REFERENCE_TITLE}

Add Book Reference
    Go To Create Page
    Select Options By  id=reference_type  text  ${BOOK_TYPE}
    Fill In Form  name  ${BOOK_TITLE}
    Fill In Form  author  ${BOOK_AUTHOR}
    Fill In Form  publish_year  ${BOOK_YEAR}
    Fill In Form  publisher  ${BOOK_PUBLISHER}
    Submit Form

Add Article Reference
    Go To Create Page
    Select Options By  id=reference_type  text  Article
    Fill In Form  name  ${ARTICLE_TITLE}
    Fill In Form  author  ${ARTICLE_AUTHOR}
    Fill In Form  publish_year  ${ARTICLE_YEAR}
    Fill In Form  volume  ${ARTICLE_VOLUME}
    Fill In Form  pages  ${ARTICLE_PAGES}
    Submit Form

Add DOI Reference
    Go To Create By DOI Page
    Fill In Valid DOI Value
    Submit Form
    Submit Form

Fill In Valid DOI Value
    Fill In Form  doi  ${DOI}
