from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from itertools import groupby
from odoo.tools import float_is_zero, float_compare

class SaleOrder(models.Model):
    _inherit='sale.order'

    def _get_default_note(self):
        result = """
        <div>
            <p class="terms">Payment terms are</p>
            <ul><li>15% in advance</li><ul/>
        </div>"""

        return result
    def _get_default_first_content_html(self):
        # hardcoded link: FP and PO request.
        return """

        <p>Dear Sir,</p>
        <p>FlarOman is pleased to submit the following Technical quotation to provide 4X Flare tip
        and Pilot System Packages for Fahud Station C_D_E_F Locations.</p>
        <p>This quotation is based on providing a standard FlarOman Flare System Package based
        on our previous experience as well as the information contained within the specifications
        and communications to date. Any deviation from the information that has been provided
        may require equipment alterations.</p>
        <p>Thank you for the opportunity to quote on this project. If you require any further information
        or have any questions, please feel free to contact myself at your earliest convenience.</p>
        <p>Best Regards,</p>
        <p>FlarOman</p>
                """
#     def _get_default_section1_content_html(self):
#         # hardcoded link: FP and PO request.
#         return """
#          <p>For our quotation on Fahud Station C_D_E_F, FlarOman is recommending the installation
# of replacement Utility Flare Tips (like for like), mounted on existing Flare Stacks along with
# an Electronic / Pilot Flare Ignition System using existing Ignition Control Panel as
# requested.</p>
#        <p><b><u>General notes:</u></b></p>
#              <p>- Dispersion calculations to be provided after award as all compositions specific
# gravities are lighter than air and will not be a concern.</p>
#            <p>  - 4.1.1.e Please confirm 480m cable length?</p>
# <p>- 4.2.6 Station C_E combined as requested</p>
# <p>- 4.2.15 Please confirm CFD Analysis requirement?</p>
# <p>- 6.7 Based on latest experience, High Energy High Voltage is preferred. We can offer
# an option to implement the same using current existing ICP, please advise?</p>
#
#         """

    def _get_default_flare_system_design_html(self):
        return """
    <div class="page" style="page-break-after:always;">
    <p>For our quotation, <strong>FlarOman</strong> is recommending the installation of:</p>
        <p>• LLP / LP Flare Tips mounted on a Guy Supported Flare Stacks (common structure).
        The  package include an Automatic / Manual operated Electronic Pilot Flare Ignition
        System (HEI) and a manual Flame Front Generator (FFG). The system is operated
        from local Flare Ignition Control Panel.</p> 
    <br/>
    <p>All <strong>FlarOman</strong> Flare Tips come complete with integral design Flame Retention Nozzle / Ring
    and Purge Reduction Devices (Velocity Seals), as well as a Conical Windshourd. These
    Flare Tips are designed to provide improved flare performance under all flaring and ambient
    conditions. Through their design they will increase overall flare tip life, reduce purge gas
    consumption, reduce internal combustion and stop air entrainment at the flare tips thus
    prevent flashback within the flare systems. The need for Molecular Seals and Refractory
    Lined Flare Tips has therefore been eliminated.<p/>
    <br/>
    <p><strong>NOTES and EXCEPTIONS:</strong></p>
        &#160;• 2x Pilots included in-line with API c/w 90m of power and thermocouple cable between base of stack and ICP as per new MDS.<br/>
        &#160;• 35m Stack offered as per minimum height from MDS<br/>
        &#160;• Ladders and Platforms have been removed as per closed TQ but offered as an option as per new MDS.<br/>
        &#160;• 2x IR Monitors offered as an option<br/>
        &#160;• Davit typically not required for 35m stack as easier to use picker / man basket, hence not offered.<br/>
        &#160;• Site work is not included and  only supervision has been offered on a daily rate basis.<br/>
        &#160;• Guy wire tensioning can also be offered as a separate contract.<br/>
        &#160;• We offered a 316SS flanged valve train.<br/>
        &#160;• We confirm smokeless pilot operation as per new MR<br/>
        &#160;• We included conventional flares however based on provided composition we anticipate both flares to smoke above Ringelmann 2.<br/>
        &#160;• As per typical packages in the region, 2x FFG line and 1x pilot line included as per PID<br/>
        &#160;• Flaroman thermowell are fabricated and more robust than cast.<br/>
        &#160;• Audio Visual Alarm not included as all signals are back to DCS<br/>
        <div style="page-break-after: always;"/><div style="height:60px;"/>
        &#160;• DS to be filled after award.<br/>
        &#160;• PWHT not required nor included <br/>
        &#160;• Cast alloy ICP offered in-line with all other packages in the region<br/>
        &#160;• Hazop / SIL review to be discussed fairly if any changes required.<br/>
        &#160;• No Aircraft Warning Lights offered as per ICAO since structure is < 45m.<br/>
        &#160;• Propane backup for 8hrs included (cylinder by other on lease contract)<br/>
        </div>
         """

    def _get_default_equipment_scope_supply_html(self):
        for each in self:
            each.equipment_scope_supply= """
    <div class="page" style="page-break-after:always;">
    <p><strong><u>2.1:	LLP / LP FLARE HEI-FFG IGNITION SYSTEM c/w 35m OVERAL HEIGHT STACK:</u></strong></p>
    &#160;A)&#160; One (1) FlarOman 35m O/H Guy Supported c/w LLP / LP Flare Tips / Stacks.<br/>
    &#160;B)&#160; Two (2) FlarOman Energy Efficient Pilots (310S/316SS).<br/>
    &#160;C)&#160; Two (2) FlarOman High Energy Pilot Ignitors (10,000V AC).<br/>
    &#160;D)&#160; Two (2) FlarOman Dual Element Pilot Thermocouples (310SS).<br/>
    &#160;E)&#160; One (1) Set of 30m Flare Stack High Temp Thermocouple Cables.<br/>
    &#160;F)&#160; One (1) Set of 90m Standard Thermocouple Cables from stack base to ICP.<br/>
    &#160;G)&#160; One (1) Set of 30m Flare Stack High Voltage Cables.<br/>
    &#160;H)&#160; One (1) Set of 90m Standard Power Cable from stack base to ICP.<br/> 
    &#160;I)&#160; Two (2) 31.3m Flare Stacks (CS) <br/>
    &#160;J)&#160; One (1) FlarOman Flare Ignition Control Panel (240VAC UPS / Hazardous Area)<br/>
    &#160;K)&#160; One (1) Set of Pilot Fuel Gas / Manual FFG Instrumentation.<br/>
    &#160;L)&#160; One (1) ICP / Instrumentation Stand (CS).<br/>
    &#160;M)&#160; All necessary Flare Tip / Flare Ignition System Crating.<br/>
    &#160;N)&#160; All necessary Vendor Drawings and Documentation.<br/>
    <br/>
    <p>Total Flare Package Price as per above 	………………………………………%s</p>
    <br/>
    <p><strong><u>Option:</u></strong></p>
    <br/>
    <p><strong>2.2:	Warranty for additional 6months ……………………………………%s</strong></p>
    <p><strong>2.3:	Ladders and Platforms for 35m stack………………………………%s</strong> </p>
    <p><strong>2x IR main flame monitor………………………………………………%s</strong></p>
    </div>
    """%(self.estimation_id.ttl_flare_price, self.estimation_id.warranty_additional, self.estimation_id.ladder_price, self.estimation_id.ttl_ir_price)

    def _get_default_equipment_spare_parts_html(self):
        for each in self:
            each.equipment_spare_parts =  """
    <div class="page" style="page-break-after:always;">
    <p><strong>A)	Startup / Commissioning Spare Parts Package per location</strong></p>
    <table>
    <tr><td colspan="2" class="text-center"><strong><u>Qty<u/></strong></td>
    <td colspan="2" class="text-center"><strong><u>Product Description</u></strong></td></tr>
    <tr><td colspan="2">1</td>
    <td colspan="2">High Voltage Ignitor</td></tr>
    <tr><td colspan="2">1</td>
    <td colspan="2">Ignition Transformer</td></tr>
    <tr><td colspan="2">1</td>
    <td colspan="2">Type K Dual Element Thermocouple </td></tr>
    </table>
    <p><strong>Total Price for Startup / Commissioning Spare Parts………………………………………………%s</strong></p>
    <br/>
    <p><strong>B)	Two Year Operational Spare Parts Package per location</strong></p>
    <table>
    <tr><td colspan="2" class="text-center"><strong><u>Qty<u/></strong></td>
    <td colspan="2" class="text-center"><strong><u>Product Description</u></strong></td></tr>
    <tr><td colspan="2">3</td>
    <td colspan="2">High Voltage Ignitor</td></tr>
    <tr><td colspan="2">3</td>
    <td colspan="2">Ignition Transformer</td></tr>
    <tr><td colspan="2">3</td>
    <td colspan="2">Type K Dual Element Thermocouples</td></tr>
    <tr><td colspan="2">10percentage</td>
    <td colspan="2">Bolting</td></tr>
    <tr><td colspan="2">300percentage</td>
    <td colspan="2">Gaskets</td></tr>
    </table>
    <br/>
    <p><strong>Two Year Operational Spare Parts Package Price………………………………………………%s</strong></p>
    </div>
    """%(self.estimation_id.ttl_startup_price ,self.estimation_id.ttl_spare_price)


    def _get_default_technician_service_html(self):
        for each in self:
            each.technician_service =  """
    <div class="page" style="page-break-after:always;">
    <p>The following are day rates for a FlarOman Technician to assist in the Equipment Assembly, Installation, Pre-Commissioning and / or Commissioning. The day rate does not include taxes, tariffs, subsistence and other charges applicable in country of travel.</p>
    <br/>
    <p><strong>Day rate for Technician (10 hour day onsite)………………………………………………%s</strong></p>
    <p><strong>Hour rate for Technician (After 10 hour day)………………………………………………%s</strong></p>
    <p><strong>Day rate for Technician (10 hour day for public Holiday )…………………%s</strong></p>
    <br/>
    <p><strong>FlarOman</strong> Technician would be responsible for providing his PPE, lap top computer and small hand tools.</p>
    <br/>
    <p><strong>Customer</strong> would be responsible for all ground transportation from Muscat / Site / Muscat, all Site accommodations / meals / local ground transportation and Site safety training / work permits.</p>
    <br/>
    <p><strong>FlarOman</strong> Technician day rate starts from the time our Technician leaves Muscat office and until his return.</p>
    <br/>
    <p><strong>FlarOman</strong> would prefer that the Technician Services be ordered separately from the Equipment / Spare Parts order.</p>
    </div>
    """%(self.estimation_id.ttl_day_rate_price ,self.estimation_id.ttl_hour_rate_price ,self.estimation_id.ttl_day_rate_public_price)


    def _get_default_term_and_conditions_html(self):
            return """
    <p><strong>ACCEPTANCE OF PURCHASE:</strong></p>
    <br/>
    <p>The contract and delivery schedule will not start until <strong>FlarOman</strong> receives a copy of the formal Purchase Order or Letter of Intent.</p>
    <br/>
    <p>Purchase Order in the name of <strong>Majees Technical Services LLC</strong>.</p>
    <br/>
    <p><strong>DELIVERY SCHEDULE:</strong></p>
    <br/>
    <p>Delivery from Purchase Order / LOI date: <strong>24 weeks</strong> (All Critical Drawings to be Approved for Construction after first Submission)</p>
    <br/>
    <p>6 weeks for Order Processing, Engineering and GA Drawings / Documentation.</p>
    <br/>
    <p>All drawings / documentation to be provided in PDF format. All drawings / documentation to be submitted to the customer, or their appointed Consultant Engineering firm, for approval via email only. All drawings / documentation to be approved and returned to FlarOman via email only. Any drawings or documentation returned to FlarOman via courier to be to the customer, or their appointed Consultant Engineering firm’s account. All communications to be direct between FlarOman and the customer or their appointed Consultant Engineering firm. All these items are required in order to speed up approval / fabrication process.</p>
    <br/>
    <p>1 weeks for customer approval of Engineering / GA Drawings / Documentation.</p>
    <p>The Delivery Schedule is based upon drawing / documentation approval by the customer <strong>as a hold point</strong> therefore, any delay in approving and returning these drawings / documentation by the customer will delay the delivery at customer’s expense. Any drawings that are not approved by customer, or their appointed Consultant Engineering firm, that have to be resubmitted for approval may delay the delivery.</p>
    <div style="page-break-after: always;"/><div style="height:60px;"/>
    <p>Fabrication will not start until <strong>FlarOman</strong> is in <strong>receipt</strong> of Approved for Fabrication drawings by the delivery service as mentioned above. Any disputes over drawings / documentation provided to be resolved prior to fabrication starting. Prior to fabrication starting, delivery schedule to be reconfirmed and agreed upon between <strong>FlarOman</strong> and the customer. </p>
    <p>14 weeks for Fabrication after receipt of Approved Drawings from customer.</p>
    <p><strong>FlarOman</strong> reserves the right to order any major material required to meet the above delivery schedule upon receipt of the Purchase Order and without the customer’s prior approval. A list of this material will be provided to the customer for information only.</p>
    <p><strong>FlarOman</strong> reserves the right to make and invoice for partial shipments to meet the above delivery schedule.</p>
    <br/>
    <p><strong>Note:<strong></p>
    
    <p>
    &#160;&#160;1. Any delay in approval of drawings / documentation, delay in inspection visits and / or equipment scope of supply modification by the Customer / Consulting Engineering firm shall subsequently extend the contractual delivery date. <br/>
    &#160;&#160;2. Storage is free for 2/3weeks after the 24weeks.</p>
    <br/>
    <p><strong>TERMS OF PAYMENT:<strong></p>
    <br/>
    <p>Terms of Payment: Purchase Order and LOI complete with the following progress payment schedule (as previously agreed):</p>
    <br/>
    <p>&#160;&#160;Payment #1 -	10% of total order due upon receipt or Purchase Order.<br/>
       &#160;&#160; Payment #2 - 	25% of total order due upon receipt of major materials.<br/>
        &#160;&#160;Payment #3 - 	55% of total order due upon confirmation order is ready to ship.<br/>
        &#160;&#160;Payment #4 -	10% of total order due upon submittal of final vendor documentation. </p>
    <p>All payments due net 90 days as per FlarOman standard payment policy and to be agreed upon prior to award of contract.  
    <br/><strong>All payment to established through Letter of Credit (LC) from recognized bank in Oman.</strong></p>
    <div style="page-break-after: always;"/><div style="height:60px;"/>
    <p> Purchase Order in the name of FlarOman. Terms and conditions to be agreed upon prior to award of contract. </p>
    <br/>
    <p>Quotation is valid for 90 days.</p>
    <p>All pricing quoted in USD Funds.</p>
    <p>Terms of Delivery: Crated Ex Works FlarOman facility, Oman.</p>
    <p>After receipt of order, pricing to remain valid for the duration of the order based on the delivery schedule indicated above. Any delay in the delivery of the equipment by the customer may require delayed delivery charges / storage charges to be imposed by <strong>FlarOman.</strong></p>
    <p><strong>CANCELLATION CHARGES:<strong></p>
    <p>
            &#160;&#160;i. No Cancellation Charges for the first 2 weeks from the Receipt of PO. <br/>
            &#160;&#160;ii. 20% of the PO value shall be charged as Cancellation Fees if the PO is cancelled within 3 to 5 weeks from the receipt of PO.<br/>
            &#160;&#160;iii. 50% of the PO value shall be Charged as Cancellation Fees if the PO is Cancelled within 6 to 10 weeks from the receipt of the PO. <br/>
            &#160;&#160;iv. 100% of the PO value shall be charged as Cancellation fees if PO is Cancelled after 10 weeks from the receipt of the PO.</p>
    <br/>
    <p><strong>STANDARD FLARE EQUIPMENT WARRANTY:<strong></p>
    <p>FlarOman Standard New Equipment Warranty will apply for this project. </p>
    <p>FlarOman shall warrant all Flare Equipment material / workmanship for a period of twenty four (24) months from the date of shipping / invoicing or eighteen (18) months from the date of commissioning / startup, whichever occurs first.</p>
    <p>Warranty provides for the labour / material to repair the Flare Equipment by FlarOman at either a FlarOman designated shop or, if possible, onsite</p>
    <p>Warranty does not include cranes / labour to dismantle / reassemble, load / unload onto trucks/barges or freight to remove / return to location. </p>
    <div style="page-break-after: always;"/><div style="height:60px;"/>
    <p>FlarOman warranty provides replacement of defective Flare Ignition Equipment parts on a F.O.B., Muscat, Oman basis only. </p>
    <p>Incidental and consequential damages are not included or covered. The foregoing warranty is in lieu of all other warranties expressed or implied.</p>
    """


    def _get_default_flare_equipment_spec_html(self):
            return """
    <div class="page" style="page-break-after:always;">
    <p><strong>A.1)	LP UTILITY FLARE TIP:</strong></p>
    <br/>
    <table>
    <tr><td colspan="2">Flare Tip Diameter / Length</td> <td colspan="2">12” diameter / 3.7m</td></tr>
    <tr><td colspan="2">Flare Tip Body </td><td colspan="2">Material - SS310S </td></tr>
    <tr><td colspan="2">Flame Retention Vanes </td><td colspan="2">Material - SS310S</td></tr>
    <tr><td colspan="2">Purge Reduction Device</td><td colspan="2">Material - SS310S</td></tr>
    <tr><td colspan="2">Earthing Boss</td><td colspan="2">Material - 316SS as per Shell Drawing S68.004</td></tr>
    <tr><td colspan="2">Nameplate</td><td colspan="2">Material - 316LSS</td></tr>
    <tr><td colspan="2">Connection: </td><td colspan="2">12” - 150# B16.5 RFWN Flange (CS)</td></tr>
    <tr><td colspan="2">Lifting Lugs</td><td colspan="2">Material - SS310S</td></tr>
    <tr><td colspan="2">Windshroud Assembly</td><td colspan="2">Material - SS310S (COMMON)</td></tr>
    </table>
    <br/>
    <p>The minimum purge rate of oxygen free gas required to prevent air entrainment thus any possible flashback within the LP Flare System is 3.2 sm3/hr.</p>
    <br/>
    <p><strong>A.2)	LLP UTILITY FLARE TIP:</strong></p>
    <br/>
    <table>
    <tr><td colspan="2">Flare Tip Diameter / Length</td> <td colspan="2">6” diameter / 3.7m</td></tr>
    <tr><td colspan="2">Flare Tip Body </td><td colspan="2">Material - SS310S</td></tr>
    <tr><td colspan="2">Flame Retention Vanes </td><td colspan="2">Material - SS310S</td></tr>
    <tr><td colspan="2">Purge Reduction Device</td><td colspan="2">Material - SS310S</td></tr>
    <tr><td colspan="2">Earthing Boss</td><td colspan="2">Material - 316SS as per Shell Drawing S68.004</td></tr>
    <tr><td colspan="2">Nameplate</td><td colspan="2">Material - 316LSS</td></tr>
    <tr><td colspan="2">Connection: </td><td colspan="2">6” - 150# B16.5 RFWN Flange (CS)</td></tr>
    <tr><td colspan="2">Lifting Lugs</td><td colspan="2">Material - SS310S</td></tr>
    </table>
    <br/>
    <p>The minimum purge rate of oxygen free gas required to prevent air entrainment thus any possible flashback within the LLP Flare System is 0.8 sm3/hr.</p>
    <br/>
    <p>100% Radiography of all Flare Burner Circumferential Butt Welds. 100% Dye Penetrate Examination of Lifting Lug Welds and 25% Dye Penetrate Examination of all General Attachment Welds.</p>
    <br/>
    <p><u>FlarOman would recommend that when you design and size your Purge Fuel Gas Instrumentation that it has the capabilities of providing 0.305 m/s (1.0 f/s) of fuel gas, maximum purge rate, to cover all possible ambient and process design conditions.</u></p>
    <br/>
    <p><strong>B)	FLAROMAN PILOT / IGNITOR / THERMOCOUPLE IGNITION SYSTEM</strong></p>
    <br/>
    <p>The following is a standard Pilot / Ignitor / Thermocouple Flare Ignition System.</p>
    <br/>
    <p>Two (2) Common FlarOman Energy Efficient Pilots each consisting of:</p>
    <br/>
    <p>
    &#160;&#160;-	Material of construction as follows: Shroud, Pilot Nozzle / Deflectors 310SS, Seal 316SS, Thermowell 316SS, Pilot Body 316SS, Venturi 310SS / 316SS, Flange 316SS, and Mounting Clips 316SS.
    &#160;&#160;-	Pilot Fuel Gas Consumption: 45 scfh (1.27 m3/hr) each at 10 psig (69 kpag).</p>
    <br/>
    <p>The Flare Pilot ensure reliable flare ignition in the most severe weather conditions. The Energy Efficient Pilot consumes only 45 scfh of fuel gas (based on natural gas at 10 psig) and has been extensively tested and proven to be stable under these severe conditions without having to increase the fuel gas pressure. Each Pilot is equipped with a Flame Retention Nozzle located inside the Pilot Burner. The Windshield that is provided with each Pilot ensures excellent flame stability even in very high cross winds. The Pilot Windshield is constructed of high temperature alloy 310SS material. Utilizing this material serves to extend the overall life of the Pilot Burner.</p>
    <br/>
    <p>Two (2) FlarOman Pilot Flame Proving Thermocouples to consist of the following:</p>
    <br/>
    <p> &#160;&#160;-	Dual Element Type K Thermocouple with Swage Connections (SS) for Pilot at top end and Junction Box at base of Flare Tip. <br/>
        &#160;&#160;-	One (1) Eex’e Junction Box (316SS) suitable for IP 66 complete with a Weidmuller Terminal Strip, two (2) Mounting Clips / Bolting (LTCS/SS) and Heat shield (316SS) at the base of the Flare Tip.<br/>
        &#160;&#160;-	High Temp Thermocouple Cable from the base of the Flare Tip to the base of the Flare Stack. <br/>
        &#160;&#160;-	One (1) Eex’e Junction Box (316SS) suitable for IP 66 complete with a Weidmuller Terminal Strip, two (2) Mounting Clips / Bolting (LTCS/SS) and Cable Gland at the base of the Flare Stack.<br/>
        &#160;&#160;-	90m Standard Thermocouple Cable from the Flare Stack to the ICP location. (Cable Tray and installation is not included and to be provided by others.)</p>
    <div style="page-break-after: always;"/><div style="height:60px;"/>
    <p>Note:	&#160;&#160;- One (1x) element per pilot terminated at base of stack<br/>
	            &#160;&#160;&#160;&#160;- One (1x) element per pilot terminated at ICP</p>
	<br/>
    <p>Each pilot comes equipped with a thermocouple to monitor pilot operation. The tip of the thermocouple is located inside of a thermowell within the pilot nozzle, thus protected from excessive thermal radiation. Added protection is provided as the top end thermowell is surrounded by the pilot air / gas mixture that keeps the top part of the thermowell / thermocouple cool.</p>
    
    <br/>
    <p>Two (2) FlarOman Electronic Pilot Ignitors each to consist of the following:</p>    
    <br/>
    <p> &#160; -	Heavy Duty Ignitor mounted inside the Pilot Nozzle.<br/>
        &#160; -	Heavy Duty Ignitor Housing (316SS) with Hi Voltage Rod / Insulator Assembly (SS / Ceramic) to base of Pilot.<br/>
        &#160; -	High Voltage ½” Flex Hose (316SS) / Hi Voltage Cable form base of Pilot to IDE.<br/>
        &#160; -	Combined Ignition Device Enclosure (IDE) IP 66 (Cast Alloy) c/w Protective Heat Shield (316SS) and Hi Temperature Ignition Transformer (10,000 Volts) located at the base of the stack.<br/>
        &#160; -	Ignitor / Pilot Stationary Mounting Brackets (316SS).<br/>
        &#160; -	High Voltage ½” Flex Hose (316SS) / Wire to Ignitor Power Supply Junction Box.<br/>
        &#160; -	Three (3) HV Cable from the base of the Ignitors on the Flare Tip to the base of the Flare Stack <br/>
        &#160; -	Standard Power Cable by 90m length from the base of the Flare Stack to the ICP location. (Cable Tray and installation is not included and to be provided by others.)<br/>
    </p>
    <br/>
    <p><strong>C)	FLAROMAN ICP / INSTRUMENTATION / SKID <strong></p><br/>
    <p>One (1) FlarOman Flare Ignition Control Panel (ICP) to consist of the following:</p><br/>
    <p>
    &#160;-	Flare Ignition Control Panel certified for use in a Class 1, Zone 1, Group II B Temperature Class T3 Hazardous Area. FlarOman has quoted an Eex’d’ Enclosure (Cast Alloy) complete with a standard degree of protection to IP66.<br/> 
    &#160;-	(1) On / Off Switch on enclosure lid.<br/>
    &#160;-	(1) Manual / Off / Automatic Switch on enclosure lid.<br/>
    &#160;-	(2) Manual Ignition Push Buttons on enclosure lid.<br/>
    <div style="page-break-after: always;"/><div style="height:60px;"/>
    &#160;-	(2) Green Pilot On Indication Lamps located on enclosure lid. <br/>
    &#160;-	(2) Red Pilot Off Indication Lamps located on enclosure lid.<br/>
    &#160;-	(1) Amber Power On Indication Lamps located on enclosure lid. <br/>
    
    &#160;-	(1) Red Auto Ignition Failure Indication Lamp located on enclosure lid.<br/>
    &#160;-	(1) Reset Pushbutton on enclosure lid.<br/>
    &#160;-	(1) Lamp Test Pushbutton on enclosure lid.<br/>
    &#160;-	(1) Internal Power Supply Breaker / Disconnect Switch.<br/>
    &#160;-	(1) Ignition PLC / Thermocouple Temperature Controller c/w all necessary Relays, Timers, Terminal Strips and Wiring for proper Automatic / Manual Operation. The Control PLC is to monitor the pilot flame through the thermocouple.<br/> 
    &#160;-	The Control Panel as quoted operates the Ignitor through the Pilot Flame Proving Thermocouples on an intermittent basis. <br/>
    &#160;-	One (1) separate Alarm Terminal Strip complete with 20% extra terminals. Alarm conditions / contacts shall be for Individual Pilot Failure, Common Pilot and Auto Ignition Failure.<br/>
    &#160;-	All necessary Nickle Plated Brass Cable Glands. <br/>
    &#160;-	Power Available: 240V AC / 50 Hz / 1 Ph.  <br/>
    &#160;-	Power Consumption: 250 watts continuous (TBC) / 500 watts during Ignition sequence.	<br/>
    &#160;-	Control Panel to be certified to Cenelec or equal.<br/>
    &#160;-	Prior to the Flare Ignition System leaving the factory, it is to be submitted to a Factory Acceptance Test (FAT). A FAT procedure to be submitted to customer for approval prior to in-house testing.<br/>
    </p>
    <br/>
    <p>One (1) Set of Combined Pilot Fuel Gas / Manual FFG Instrumentation as per:<br/></p>
    <p>&#160;• PID “FO978-P-DW-0100 R2”</p>
    <p>One (1) ICP / Instrumentation Stand to come c/w:</p>
    <br/>
    <p>
    &#160;• Freestanding Stand (CS) c/w Sun / Heat Shield (CS) and two (2) Earthing Boss (316SS) as per Shell Drawing S68.004.<br/>
    &#160;• Skid to hold ICP and Instrumentation. <br/>
    &#160;• After fabrication, sandblast and paint to FlarOman Standard.<br/>
    &#160;• Approximate dimensions are approximately 1.2 m long x 1.2 m wide x 2.2 m high. Final dimensions to be confirmed after award of contract. <br/></p>
    <br/>
    <div style="page-break-after: always;"/><div style="height:60px;"/>
    <p><strong>D)	FLAROMAN GUY SUPPORTED FLARE STACK <strong></p>
    <p>One (1) LP / LLP FlarOman Flare Stack c/w:<br/></p>
    <br/>
    <p>
    &#160;• LP Flare Stack Gas Riser (CS).<br/>
    &#160;• LLP Flare Stack Gas Riser (CS).<br/>
	&#160;• One (1) 1" diameter Pilot Line (316SS) c/w 1” – 150# RFSO Flanges (316SS), Gasket (316SS Flexitallic), Studs (A-194-B7M), Nuts (A-195-2HM), Mounting Clips / U-bolts (316SS).<br/> 
	&#160;• Two (2) 1" diameter FFG Line (316SS) c/w 1” – 150# RFSO Flanges (316SS), Gasket (316SS Flexitallic), Studs (A-194-B7M), Nuts (A-195-2HM), Mounting Clips / U-bolts (316SS).<br/> 
	&#160;• All necessary Flare Stack Lifting / Tailing Trunnions (CS).<br/>
	&#160;• Flare Stack Baseplate(s) (A-36) c/w and all necessary Bolt Holes.<br/>
	&#160;• One (1) Earthing Bosses as per Shell Drawing S68.004.<br/>
    &#160;• One (1) FlarOman Name Plate (316LSS)<br/>
    &#160;• All necessary Flare Stack guy wires and attachments <br/>
	&#160;• After fabrication, external sandblast and paint Flare Stack to PLTCS-3 Standard of SP-1246.<br/>
	&#160;• Corrosion Allowance: 1/8” (3mm) on CS / Design Wind Speed: 26 m/s mean hourly average / Design to CICIND. Deflection = H/133<br/>
    &#160;• 10% Radiography of Flare Stack Riser Circumferential Butt Welds. 100% Magnetic Particle on Trunnions and Tailing Lug, 25% Magnetic Particle of all other General Attachment filet welds only. Interpretation as per ASME B31.3.<br/>
    &#160;• Foundation and Anchor Bolts are not included and to be provided by others. <br/>
	&#160;• Structural Design Engineering, Weld Procedures, QA/QC Manual and Material Mill Certificates are included. <br/>
	&#160;• Pilot piping from the base of the Flare Stack to the Pilot Fuel Gas Instrumentation location is not included and to be provided by others.<br/><p/>
    <br/>
    <p><strong>E) 	FLARE EQUIPMENT CRATING<strong></p>
    <p><strong>F)	FLARE SYSTEM VENDOR DOCUMENTATION <strong></p>
    <p>&#160;-	All necessary Flare Tip and Flare Ignition Equipment Crating to FlarOman standard in line with Incoterms 2001.<br/></p>
    <br/>
    <div style="page-break-after: always;"/><div style="height:60px;"/>
    <p><strong>F)	FLARE SYSTEM VENDOR DOCUMENTATION <strong></p>
    <br/>
    <p>
    &#160;• All necessary Vendor Document Master List.<br/>
    &#160;• Drawings and documents shall be submitted in PDF format<br/></p>
    </div>
    """
    first_content = fields.Html('content', default=_get_default_first_content_html)
    flare_system_design = fields.Html('General Notes', default=_get_default_flare_system_design_html)
    equipment_scope_supply = fields.Html('Equipment Scope of Supply', compute=_get_default_equipment_scope_supply_html)
    equipment_spare_parts = fields.Html('Equipment Spare Parts List', compute=_get_default_equipment_spare_parts_html)
    technician_service = fields.Html('Technician Services', compute=_get_default_technician_service_html)
    term_and_conditions = fields.Html('Terms and Conditions', default=_get_default_term_and_conditions_html)
    # technical_notes = fields.Html('Terms and Conditions', default=_get_default_technical_notes_html)
    flare_equipment_spec = fields.Html('Flare Equipment Specification', default=_get_default_flare_equipment_spec_html)

    # section1_content = fields.Html('content', default=_get_default_section1_content_html)


    project_id = fields.Many2one('custom.project','Project Name')
    director_id = fields.Many2one('res.users','Director – Engineering & Proposals')
    pdo_rfx_no = fields.Char('PDO Rfx Number')
    pdo_rfx_name = fields.Char('PDO Rfx Name')
    quotation_type = fields.Selection([('technical','Technical')])
    # general_notes_ids = fields.One2many('general.notes','sale_id','General Notes')
    # equipment_scope_ids = fields.One2many('equipment.scope.supply','sale_id','Equipment Scope of Supply')
    # equipment_spare_parts_ids = fields.One2many('equipment.spareparts','sale_id','Equipment Spare Parts List')
    # technician_service_ids = fields.One2many('technician.services','sale_id','Technician Services')
    # term_and_conditions = fields.One2many('terms.conditions','sale_id','Terms and Conditions')
    technical_notes = fields.One2many('technical.notes','sale_id','Technical Notes and Exceptions')
    # flare_equipment_spec_ids = fields.One2many('flare.equipment.specification','sale_id','Flare Equipment Specification')

class FlareEquipmentSpecification(models.Model):
    _name='flare.equipment.specification'

    name = fields.Text('Name')
    sale_id = fields.Many2one('sale.order')

class EquipmentSparePartsList(models.Model):
    _name='equipment.spareparts'

    name = fields.Text('Name')
    sale_id = fields.Many2one('sale.order')

class TechnicalNotes(models.Model):
    _name='technical.notes'

    name = fields.Text('Name')
    sale_id = fields.Many2one('sale.order')




class GeneralNotes(models.Model):
    _name = 'general.notes'

    name = fields.Text('Name')
    sale_id = fields.Many2one('sale.order')


class EquipmentScopeofSupply(models.Model):
    _name = 'equipment.scope.supply'


    name = fields.Char('Name')
    sale_id = fields.Many2one('sale.order')

class TechnicianServices(models.Model):
    _name = 'technician.services'

    name = fields.Char('Name')
    sale_id = fields.Many2one('sale.order')
class TermsAndConditions(models.Model):
    _name = 'terms.conditions'

    name = fields.Char('Name')
    sale_id = fields.Many2one('sale.order')