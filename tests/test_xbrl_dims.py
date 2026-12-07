from capex.xbrl_dims import parse_instance

XML = b"""<?xml version="1.0"?>
<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance" xmlns:xbrldi="http://xbrl.org/2006/xbrldi"
  xmlns:us-gaap="http://fasb.org/us-gaap/2024" xmlns:iso4217="http://www.xbrl.org/2003/iso4217">
 <xbrli:unit id="usd"><xbrli:measure>iso4217:USD</xbrli:measure></xbrli:unit>
 <xbrli:context id="cip24"><xbrli:entity><xbrli:identifier scheme="x">1</xbrli:identifier><xbrli:segment>
   <xbrldi:explicitMember dimension="us-gaap:PropertyPlantAndEquipmentByTypeAxis">us-gaap:ConstructionInProgressMember</xbrldi:explicitMember>
  </xbrli:segment></xbrli:entity><xbrli:period><xbrli:instant>2024-12-31</xbrli:instant></xbrli:period></xbrli:context>
 <xbrli:context id="cip23seg"><xbrli:entity><xbrli:identifier scheme="x">1</xbrli:identifier><xbrli:segment>
   <xbrldi:explicitMember dimension="us-gaap:PropertyPlantAndEquipmentByTypeAxis">us-gaap:ConstructionInProgressMember</xbrldi:explicitMember>
   <xbrldi:explicitMember dimension="us-gaap:StatementBusinessSegmentsAxis">x:CloudMember</xbrldi:explicitMember>
  </xbrli:segment></xbrli:entity><xbrli:period><xbrli:instant>2023-12-31</xbrli:instant></xbrli:period></xbrli:context>
 <xbrli:context id="land24"><xbrli:entity><xbrli:identifier scheme="x">1</xbrli:identifier><xbrli:segment>
   <xbrldi:explicitMember dimension="us-gaap:PropertyPlantAndEquipmentByTypeAxis">us-gaap:LandMember</xbrldi:explicitMember>
  </xbrli:segment></xbrli:entity><xbrli:period><xbrli:instant>2024-12-31</xbrli:instant></xbrli:period></xbrli:context>
 <us-gaap:PropertyPlantAndEquipmentNet contextRef="cip24" unitRef="usd" decimals="-6">9000000</us-gaap:PropertyPlantAndEquipmentNet>
 <us-gaap:PropertyPlantAndEquipmentGross contextRef="cip24" unitRef="usd" decimals="-6">26800000</us-gaap:PropertyPlantAndEquipmentGross>
 <us-gaap:PropertyPlantAndEquipmentGross contextRef="cip23seg" unitRef="usd" decimals="-6">5</us-gaap:PropertyPlantAndEquipmentGross>
 <us-gaap:PropertyPlantAndEquipmentGross contextRef="land24" unitRef="usd" decimals="-6">7</us-gaap:PropertyPlantAndEquipmentGross>
</xbrli:xbrl>"""


def test_reads_the_cip_member_alone_and_prefers_gross():
    assert parse_instance(XML) == {2024: (26800000.0, "PropertyPlantAndEquipmentGross", "ConstructionInProgressMember")}


def test_sums_parts_when_there_is_no_total_member():
    xml = XML.replace(b"us-gaap:ConstructionInProgressMember</xbrldi:explicitMember>\n  </xbrli:segment></xbrli:entity><xbrli:period><xbrli:instant>2024",
                      b"x:ConstructionInProgressSoftwareMember</xbrldi:explicitMember>\n  </xbrli:segment></xbrli:entity><xbrli:period><xbrli:instant>2024")
    xml = xml.replace(b"us-gaap:LandMember", b"x:ConstructionInProgressOtherMember")
    got = parse_instance(xml)[2024]
    assert got[0] == 26800000.0 + 7 and got[2] == "ConstructionInProgressOtherMember + ConstructionInProgressSoftwareMember"
