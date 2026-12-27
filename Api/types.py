from enum import Enum
from typing import Annotated, List, Literal, Union
from pydantic import BaseModel, Field


class SectionTypes(str, Enum):
    BulletPoint = "BulletPoint"
    FourPointExperience = "FourPointExperience"
    TwoPointExperience = "TwoPointExperience"
    Text = "Text"


class FourPointExperience(BaseModel):
    title: str
    subHeader1: str
    subHeader2: str
    subHeader3: str
    description: str


class TwoPointExperience(BaseModel):
    title: str
    subHeader1: str
    description: str


class FourPointSection(BaseModel):
    sectionType: Literal[SectionTypes.FourPointExperience]
    value: List[FourPointExperience]


class TwoPointSection(BaseModel):
    sectionType: Literal[SectionTypes.TwoPointExperience]
    value: List[TwoPointExperience]


class BulletPointSection(BaseModel):
    sectionType: Literal[SectionTypes.BulletPoint]
    value: str


class TextSection(BaseModel):
    sectionType: Literal[SectionTypes.Text]
    value: str


class JobSectionItemBase(BaseModel):
    section: str


class FourPointJobSection(FourPointSection, JobSectionItemBase):
    pass


class TwoPointJobSection(TwoPointSection, JobSectionItemBase):
    pass


class BulletPointJobSection(BulletPointSection, JobSectionItemBase):
    pass


class TextJobSection(TextSection, JobSectionItemBase):
    pass


JobSectionData = Annotated[
    Union[
        FourPointJobSection,
        TwoPointJobSection,
        BulletPointJobSection,
        TextJobSection,
    ],
    Field(discriminator="sectionType"),
]

JobData = List[JobSectionData]