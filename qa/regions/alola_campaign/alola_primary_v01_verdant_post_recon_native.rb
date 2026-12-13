# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_reward_native"
require_relative "alola_primary_v01_route2_recon_native"
require_relative "alola_primary_v01_verdant_post_recon"

module AlolaPrimaryV01VerdantPostReconProbe
  J=BlueAlolaV01VerdantPostRecon
  R=BlueAlolaV01VerdantReward
  C=BlueAlolaV01VerdantChamber
  P=AlolaPrimaryV01VerdantChamberProbe
  Y=AlolaPrimaryV01SchoolyardProbe
  H=AlolaPrimaryV01HauProbe
  A=BlueAlolaFirstHauPrimary
  N=AlolaHomeNative
  STAND=[6032,15,27].freeze
  ROUTE=[6011,37,8].freeze
  MARK="ALOLA_PRIMARY_V01_VERDANT_POST_RECON_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_VERDANT_POST_RECON_REOPEN_OK"

  # QA presses Use only while a known story message is actually rendered.
  # Movement, event triggers, transfers, battle detection and the game UI are unchanged.
  module DialogueInput
    def trigger?(key)
      return true if AlolaPrimaryV01VerdantPostReconProbe.advance_message?(key)
      super
    end
  end

  def self.advance_message?(key)
    return false unless @message_window
    A.need(System.uptime<@message_window,"native Verdant dialogue did not dismiss")
    key==Input::USE || (Input.const_defined?(:C) && key==Input::C)
  end

  def self.show_for_qa
    A.need(!@message_window,"nested Verdant dialogue")
    @message_window=System.uptime+6
    yield
  ensure
    @message_window=nil
  end

  module OfferLine
    def say(line)
      return super unless line=="A prova ainda não terminou."
      AlolaPrimaryV01VerdantPostReconProbe.show_for_qa { super(line) }
    end
  end

  def self.walk(tag)
    File.readlines("Data/alola-primary-v01-verdant-post-recon-#{tag}.csv",chomp:true).each do |line|
      dir,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(dir,[id,x,y])
    end
  end

  def self.exit_gallery(destination,facing)
    Y.action(1,2,STAND,destination,facing,timeout:80)
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"post-Recon save outside QA")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid post-Recon predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    J.install!
    BlueAlolaV01VerdantBridge.install!
    A.need(BlueAlolaV01VerdantOffer.verified_gallery? && J.state && !File.exist?("Data/Map6012.rxdata"),
      "post-Recon must start after Ilima with the exact scene and sealed Route 3")
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    lines=[]
    fights=0
    Input.singleton_class.prepend(DialogueInput)
    BlueAlolaV01VerdantOffer.singleton_class.prepend(OfferLine)
    say=J.method(:say)
    J.define_singleton_method(:say) do |line|
      lines << line.dup
      AlolaPrimaryV01VerdantPostReconProbe.show_for_qa { say.call(line) }
    end
    EventHandlers.add(:on_end_battle,:alola_primary_v01_post_recon_no_fights,proc { |*_| fights+=1 })
    heard_route=BlueAlolaV01Route2Recon.state
    bag=R::INV.inventory
    roster=AlolaPrimaryV01Route2ReconProbe.roster_signature
    if phase=="verdant_post_recon_v01"
      A.need(A.position==R::AT && !J.state["seen"],"not the authentic chamber reward save")
      H.scene(fence) do
        AlolaPrimaryV01VerdantRewardProbe.walk("pedestal")
        P.walk("out")
        P.leave
        A.need(A.position==P::FRONT && lines.empty? && !J.play(nil),"arrival or direct call started the scene")
        $game_player.turn_generic(2)
        owner=$PokemonGlobal.instance_variable_get(R::FIELD)
        begin
          $PokemonGlobal.instance_variable_set(R::FIELD,nil)
          walk("scene")
          walk("to-exit")
          exit_gallery(STAND,2)
          A.need(A.position==STAND && lines.empty? && !J.state,"gallery escaped or replayed a scene before Ilima")
          walk("from-exit")
        ensure
          $PokemonGlobal.instance_variable_set(R::FIELD,owner)
        end
        A.need(A.position==P::FRONT,"not back at chamber stairs")
        walk("scene")
        row=J.state
        A.need(row && row["seen"] && lines.map { |line| line.split(":").first }==row["cast"],
          "native step did not play both expected edition lines")
        walk("to-exit")
        exit_gallery(ROUTE,8)
      end
      A.need(A.position==ROUTE && fights.zero? && J.state["seen"] && lines.length==2 &&
        BlueAlolaV01Route2Recon.state==heard_route && bag==R::INV.inventory &&
        roster==AlolaPrimaryV01Route2ReconProbe.roster_signature && File.binread(slot)==bytes &&
        Dir.empty?(fence) && Game.save("File A",safe:true),"post-Recon changed party or rewards, moved the wrong way or wrote outside QA")
      marker=MARK
    else
      A.need(phase=="verdant_post_recon_v01_cold" && A.position==ROUTE && J.state["seen"],"post-Recon receipt missing on reopen")
      H.scene(fence) do
        Y.action(25,2,ROUTE,STAND,8,timeout:80)
        walk("from-exit")
        walk("scene")
        A.need(lines.empty? && J::ACTORS.keys.all? { |id| $game_map.events[id].character_name.empty? },
          "post-Recon replayed or kept actors visible")
        walk("to-exit")
        exit_gallery(ROUTE,8)
      end
      A.need(A.position==ROUTE && fights.zero? && J.state["seen"] && lines.empty? &&
        BlueAlolaV01Route2Recon.state==heard_route && R::INV.inventory==bag &&
        roster==AlolaPrimaryV01Route2ReconProbe.roster_signature && File.binread(slot)==bytes && Dir.empty?(fence),
        "post-Recon cold revisit changed combat state, history or save")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,C::GALLERY,1].join(","))
    puts marker
  ensure
    EventHandlers.remove(:on_end_battle,:alola_primary_v01_post_recon_no_fights)
  end
end
