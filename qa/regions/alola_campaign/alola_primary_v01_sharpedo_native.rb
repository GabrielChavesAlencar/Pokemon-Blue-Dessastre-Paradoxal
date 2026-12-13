# frozen_string_literal: true
require_relative "alola_primary_v01_po_town_request_native"
require_relative "alola_primary_v01_sharpedo"
module AlolaPrimaryV01SharpedoProbe
  T=BlueAlolaV01SharpedoJet
  P=AlolaPrimaryV01PoTownRequestProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_SHARPEDO_WATER_ROUTE16_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_SHARPEDO_WATER_ROUTE16_REOPEN_OK"
  class << self
    attr_accessor :charge
  end
  module Button
    def charge_enabled?; AlolaPrimaryV01SharpedoProbe.charge; end
  end
  def self.settle(at)
    limit=System.uptime+12
    loop do
      Graphics.update
      Input.update
      $scene.update
      A.need(System.uptime<limit,"Sharpedo native movement did not arrive at #{at}")
      break if A.position==at && N.idle?
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-sharpedo-#{tag}.csv",chomp:true).each do |line|
      m,d,x,y=line.split(",").map { |v| Integer(v) }
      if m==6024 && [x,y]==T::ROCK && T.rock
        A.need(T.mounted? && !$game_player.passable?($game_player.x,$game_player.y,d),"unboosted Sharpedo bypassed rock")
        self.charge=true
        $game_player.move_generic(d,true)
        settle([m,x,y])
        self.charge=false
        A.need($game_self_switches[[6024,5,"A"]] && !T.rock,"boost did not break owned rock")
      else
        N.step(d,[m,x,y])
      end
    end
  end
  def self.mount(dir,at)
    $game_player.turn_generic(dir)
    A.need(ItemHandlers.triggerUseInField(T::T::PAGER)==1,"Ride Pager did not use Sharpedo")
    settle(at)
    A.need(T.mounted? && $PokemonGlobal.surfing && !$PokemonGlobal.bicycle && $game_player.character_name==T::MOUNT,
      "Sharpedo did not board in native Surf state")
  end
  def self.port(key)
    m,_,i,_,at,d,_,dst=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*at],dst[1,3],dst[4],timeout:115)
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Sharpedo requires the inherited Ride Pager and Ghostium Z")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Sharpedo save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Sharpedo needs authentic Grimsley checkpoint")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install! && T.allowed?,"Sharpedo did not bind route or Ride Pager")
    $game_system.encounter_disabled=true
    T.singleton_class.prepend(Button)
    self.charge=false
    bag=T::P::T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="sharpedo_v01"
      A.need(A.position==[6024,34,32] && !T.crossing_done? && !T.mounted?,"Sharpedo should start beside Grimsley")
      H.scene(box) do
        walk("shore")
        A.need(!$game_player.passable?($game_player.x,$game_player.y,8),"shore could be crossed on foot")
        mount(8,[6024,34,26])
        walk("water")
        N.step(8,[6024,17,7])
        T.sync!
        A.need(T.crossing_done? && !T.mounted? && !$PokemonGlobal.surfing,"Sharpedo did not dismount on the approved north beach")
        walk("upper")
        port(:into_sixteen)
        walk("sixteen-north")
      end
      A.need(A.position==[6025,11,1] && T.crossing_done?,"Route 16 gate did not follow a genuine crossing")
      marker=MARK
    elsif phase=="sharpedo_v01_cold"
      A.need(A.position==[6025,11,1] && T.crossing_done? && $game_self_switches[[6024,5,"A"]],
        "Sharpedo crossing or broken rock not persisted")
      H.scene(box) do
        walk("sixteen-back")
        port(:out_sixteen)
        walk("upper-back")
        mount(2,[6024,17,8])
        walk("water-back")
        N.step(2,[6024,34,27])
        T.sync!
        A.need(T.crossing_done? && !T.mounted? && !$PokemonGlobal.surfing &&
          $game_player.character_name!=T::MOUNT,"return shore kept Sharpedo mounted")
      end
      marker=COLD
    else
      raise "unknown Sharpedo water proof"
    end
    A.need(T::P::T::INV.inventory==bag && !File.exist?("Data/Map6068.rxdata") &&
      File.binread(slot)==old && Dir.empty?(box),"Sharpedo changed another region or opened the unmounted meadow")
    A.need(Game.save("File A",safe:true),"could not save authentic Route 16") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6025,1].join(","))
    puts marker
  ensure
    self.charge=false
  end
end
