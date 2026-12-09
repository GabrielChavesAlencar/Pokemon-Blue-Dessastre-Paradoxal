# Same-session continuity only. This is not the installed campaign.
module AlolaRoute03KukuiIkiQA
  MARK="ALOLA_AL01BK_NATIVE_KUKUI_BRIDGE_IKI_CHAIN_OK"
  MERGE=[6012,32,14].freeze
  LIP=[6012,35,27].freeze
  LAND=[6010,16,1].freeze
  IKI=[6010,7,1].freeze
  TOWN=[6000,14,25].freeze
  PLATFORM=[6000,14,9].freeze

  def self.need(ok,text)
    AlolaReconContactQA.need(ok,"same-session Iki: #{text}")
  end

  module Witness
    def run
      # This scenario exceeds the real 300-step autosave interval. Only that
      # exact callback is suspended; the installed save fence remains active.
      suspended=EventHandlers.remove(:on_player_step_taken,:auto_save)
      AlolaRoute03KukuiIkiQA.need(suspended.instance_of?(Proc) &&
        File.basename(suspended.source_location.fetch(0)).include?("Auto Multi Save.rb"),
        "verified autosave handler missing from this disposable process")
      super
      AlolaRoute03KukuiIkiQA.need(position==MERGE && still? && @kukui_invites.keys==%w[Dulse Soliera],
        "Kukui did not hand off at the expected point in the same session")
      baseline=recon_progress
      seam=AlolaHomeNative
      seam.instance_variable_set(:@iki_crossings,0)
      @bridge_ticket_used=false
      @ticket_denied=0
      invite=@kukui_invites.fetch("Dulse")
      seam.leg(6012,"forward",LIP,16)
      seam.step(2,LIP,false)
      AlolaRoute03KukuiIkiQA.need(!bridge_from_invite(invite.dup.freeze) && position==LIP,
        "cloned invitation opened the bridge")
      AlolaRoute03KukuiIkiQA.need(bridge_from_invite(invite) && position==LAND,
        "owned invitation did not use the native bridge")
      seam.leg(6010,"forward",IKI,9)
      seam.step(8,IKI,false)
      seam.iki_door(IKI,[7,0],8,TOWN,8)
      AlolaRoute03KukuiIkiQA.need(position==TOWN && $game_map.events.empty?,"wrong Iki arrival")
      (9..24).to_a.reverse.each { |y| seam.step(8,[6000,14,y]) }
      AlolaRoute03KukuiIkiQA.need(position==PLATFORM && still? &&
        [6011,6028,6030].none? { |mid| File.exist?("Data/Map#{mid}.rxdata") },
        "Iki plaza or unrelated passage differs")
      after_iki_platform
      (10..25).each { |y| seam.step(2,[6000,14,y]) }
      seam.step(2,TOWN,false)
      seam.iki_door(TOWN,[14,26],2,IKI,2)
      seam.leg(6010,"return",LAND,9)
      seam.step(8,LAND,false)
      seam.iki_door(LAND,[16,0],8,LIP,8)
      AlolaRoute03KukuiIkiQA.need(!bridge_from_invite(invite) && position==LIP &&
        @ticket_denied==2 && $game_map.events.keys==[902],"used invitation or bridge cleanup failed")
      seam.leg(6012,"return",MERGE,16)
      native=seam.instance_variable_get(:@iki_crossings)
      AlolaRoute03KukuiIkiQA.need(position==MERGE && still? && native==4 &&
        iki_chain_progress_preserved?(baseline),"roundtrip, ownership or progression leakage")
      File.binwrite("Data/blue-alola-route03-iki-chain-pass.txt",
        [ENV.fetch("BLUE_ALOLA_ROUTE03_NONCE"),MARK,native,82,4,@ticket_denied,1,*position,0].join(","))
    ensure
      EventHandlers.add(:on_player_step_taken,:auto_save,suspended) if suspended
    end

    def after_iki_platform; end

    def iki_chain_progress_preserved?(baseline)
      recon_progress==baseline
    end

    def bridge_from_invite(invite)
      AlolaRoute03KukuiIkiQA.need(position==LIP && still?,"bridge must start at physical face")
      unless @kukui_invites["Dulse"].equal?(invite) && invite.owner.equal?(@recon_owner) &&
        invite.goal==:iki && !@bridge_ticket_used
        @ticket_denied+=1
        return false
      end
      AlolaHomeNative.iki_door(LIP,[35,28],2,LAND,2)
      @bridge_ticket_used=true
      true
    end
  end
end

AlolaRoute03MeadowNative::Witness.prepend(AlolaRoute03KukuiIkiQA::Witness)
