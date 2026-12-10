*** Settings ***
Library  Browser

*** Variables ***
${SERVER}           localhost:5000
${DELAY}            500ms
${BROWSER}          chromium
${HEADLESS}         false
${BOOK_TITLE}       Clean Code
${BOOK_TYPE}        Book
${BOOK_AUTHOR}      Robert C. Martin
${BOOK_YEAR}        2008
${BOOK_PUBLISHER}   Prentice Hall
${ARTICLE_TITLE}    Software Engineering at Google
${ARTICLE_AUTHOR}   Titus Winters
${ARTICLE_YEAR}     2020
${ARTICLE_VOLUME}   12
${ARTICLE_PAGES}    30-35
${DOI}              10.1145/3767157
${LINK}             https://dl.acm.org/doi/10.1145/3767157
${DOI_REFERENCE_TITLE}  How Do Machine Learning Models Change?
${DOI_REFERENCE_AUTHOR}  Castaño, Joel and Cabañas, Rafael and Salmerón, Antonio and Lo, David and Martínez-Fernández, Silverio
${DOI_REFERENCE_JOURNAL}  ACM Transactions on Software Engineering and Methodology
${DOI_REFERENCE_YEAR}  2026
${DOI_REFERENCE_MONTH}  June
${DOI_REFERENCE_VOLUME}  35
${DOI_REFERENCE_NUMBER}  7
${DOI_REFERENCE_PAGES}  1–50
${DOI_REFERENCE_URL}  http://dx.doi.org/10.1145/3767157
${DOI_REFERENCE_ISSN}  1557-7392

*** Keywords ***
Open And Configure Browser
    IF  $HEADLESS == 'true'
        New Browser  browser=${BROWSER}  headless=True
    ELSE
        New Browser  browser=${BROWSER}  headless=False  slowMo=${DELAY}
    END
    New Context
    New Page  about:blank

Reset Todos
    Go To    http://${SERVER}/reset_db

Go To Create Page
    Go To    http://${SERVER}/create
    Wait For Elements State    form    visible

Go To Home Page
    Go To    http://${SERVER}

Go To Create By DOI Page
    Go To    http://${SERVER}/create/doi

Go To Create By Link Page
    Go To    http://${SERVER}/create/link

Go To Export Page
    Go To    http://${SERVER}/export-all

Page Should Be Open With Title
    [Arguments]    ${title}
    ${page_title}=  Get Text  title
    Should Contain  ${page_title}  ${title}

Page Should Contain Text
    [Arguments]  ${text}
    ${page_text}=    Get Text    body
    Should Contain    ${page_text}    ${text}

The Reference List Should Include
    [Arguments]  ${reference}
    ${page_text}=    Get Text    body
    Should Contain    ${page_text}    ${reference}

Fill In Form
    [Arguments]  ${name}  ${input}
    Fill Text    input[name="${name}"]  ${input}

DOI Reference Fields Should Be Prefilled
    ${title}=  Get Attribute  input[name="name"]  value
    Should Be Equal  ${title}  ${DOI_REFERENCE_TITLE}

    ${author}=  Get Attribute  input[name="author"]  value
    Should Be Equal  ${author}  ${DOI_REFERENCE_AUTHOR}

    ${journal}=  Get Attribute  input[name="journal"]  value
    Should Be Equal  ${journal}  ${DOI_REFERENCE_JOURNAL}

    ${year}=  Get Attribute  input[name="publish_year"]  value
    Should Be Equal  ${year}  ${DOI_REFERENCE_YEAR}

    ${month}=  Get Attribute  input[name="publish_month"]  value
    Should Be Equal  ${month}  ${DOI_REFERENCE_MONTH}

    ${volume}=  Get Attribute  input[name="volume"]  value
    Should Be Equal  ${volume}  ${DOI_REFERENCE_VOLUME}

    ${number}=  Get Attribute  input[name="number"]  value
    Should Be Equal  ${number}  ${DOI_REFERENCE_NUMBER}

    ${pages}=  Get Attribute  input[name="pages"]  value
    Should Be Equal  ${pages}  ${DOI_REFERENCE_PAGES}

    ${url}=  Get Attribute  input[name="url"]  value
    Should Be Equal  ${url}  ${DOI_REFERENCE_URL}

    ${issn}=  Get Attribute  input[name="issn"]  value
    Should Be Equal  ${issn}  ${DOI_REFERENCE_ISSN}

Submit Form
    Click    button[type="submit"]
    Wait For Load State    networkidle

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