# frozen_string_literal: true
require_relative "alola_primary_v01_big_wave_skull_native"
require_relative "alola_primary_v01_berry_fields"

module AlolaPrimaryV01BerryFieldsProbe
  C=BlueAlolaV01BerryFields
  G=BlueAlolaV01BigWaveSkull
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  P=AlolaPrimaryV01Route2BeachProbe
  Y=AlolaPrimaryV01SchoolyardProbe
  N=AlolaHomeNative
  R=[6011,14,16].freeze
  B=[6034,1,13].freeze
  E=[6034,19,13].freeze
  MARK="ALOLA_PRIMARY_V01_BERRY_FIELDS_ELDER_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_BERRY_FIELDS_REOPEN_OK"
  def self.walk(tag)
    File.readlines("Data/alola-primary-v01-berry-fields-#{tag}.csv",chomp:true).each do |line|
      d,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[id,x,y])
    end
  end
  def self.elder(want)
    Y.action(2,8,E,E,8)
    A.need(C.outcome==want,"Berry Fields elder expected #{want}, got #{C.outcome.inspect}")
  end
  def self.enter
    Y.action(22,6,R,B,6)
    A.need([$game_map.width,$game_map.height]==[36,31] && $game_map.events.keys.sort==[1,2,3],
      "wrong Berry Fields map or unrelated interior mounted")
  end
  def self.leave
    Y.action(1,4,B,R,4)
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Berry Fields proof save outside QA")
    prior=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid Berry Fields fixture")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    initial=C::B.inventory
    A.need(C.story? && G.state["gift"] && !File.exist?("Data/Map6032.rxdata"),"Berry Fields requires proven story and still-sealed trial")
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    AlolaIkiSeamSaveBoundary.install!
    C.define_singleton_method(:say) { |_| nil }
    master=false
    C.define_singleton_method(:master?) { master }
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    if phase=="berry_fields_v01"
      A.need(A.position==P::R && !C.state["oran"] && !C.state["sitrus"] &&
        $bag.quantity(:PERSIMBERRY)==0,"Berry Fields original fixture already claimed items")
      H.scene(fence) do
        walk("route-west-berry")
        honest=$PokemonGlobal.instance_variable_get(G::FIELD)
        $PokemonGlobal.instance_variable_set(G::FIELD,nil)
        event=$game_map.events.fetch(22)
        A.need([event.x,event.y,event.through,event.trigger]==[15,16,false,0],
          "Berry Fields portal page mismatch: #{[event.x,event.y,event.through,event.trigger].inspect}")
        Y.action(22,6,R,R,6)
        $PokemonGlobal.instance_variable_set(G::FIELD,honest)
        enter
        walk("entry-elder")
        elder(:oran)
        elder(:declined)
        master=true
        elder(:no_persim)
        A.need($bag.add(:PERSIMBERRY,1),"could not add isolated Persim fixture")
        elder(:sitrus)
        A.need($bag.quantity(:PERSIMBERRY)==1 && $bag.remove(:PERSIMBERRY,1),
          "showing Persim consumed it or could not clean the test fixture")
        elder(:completed)
        walk("elder-entry")
        leave
        walk("route-berry-west")
      end
      expect=initial.merge(ORANBERRY:initial.fetch(:ORANBERRY,0)+1,SITRUSBERRY:initial.fetch(:SITRUSBERRY,0)+1)
      A.need(C::B.inventory==expect && C.state["oran"] && C.state["sitrus"] &&
        Dir.empty?(fence) && File.binread(slot)==prior && A.position==P::R &&
        Game.save("File A",safe:true),"Berry Fields rewards not unique or save touched outside QA")
      marker=MARK
    else
      A.need(phase=="berry_fields_v01_cold" && A.position==P::R && C.state["oran"] && C.state["sitrus"],
        "Berry Fields receipt did not survive reopening")
      H.scene(fence) do
        walk("route-west-berry")
        enter
        walk("entry-elder")
        elder(:completed)
        walk("elder-entry")
        leave
      end
      A.need(A.position==R && C::B.inventory==initial && Dir.empty?(fence) && File.binread(slot)==prior,
        "cold Berry Fields repeated the reward or mutated the fixture")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6011,1].join(","))
    puts marker
  end
end
