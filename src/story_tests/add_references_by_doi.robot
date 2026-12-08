*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Reset Todos

*** Test Cases ***
Input DOI Leads To Prefilled Form
    Go To Create By DOI Page
    Fill In Valid DOI Value
    Submit Form
    Page Should Be Open With Title  Add reference
    DOI Reference Fields Should Be Prefilled

Adding An Article To The System Using DOI
    Go To Create By DOI Page
    Fill In Valid DOI Value
    Submit Form
    Submit Form
    The Reference List Should Include  ${DOI_REFERENCE_TITLE}

Input Invalid DOI Leads To Error
    Go To Create By DOI Page
    Fill In Invalid DOI Value
    Submit Form
    Page Should Be Open With Title  Add reference by DOI
    Page Should Contain Text  Could not retrieve reference information from DOI.

*** Keywords ***
Fill In Valid DOI Value
    Fill In Form  doi  ${DOI}

Fill In Invalid DOI Value
    Fill In Form  doi  1234.55