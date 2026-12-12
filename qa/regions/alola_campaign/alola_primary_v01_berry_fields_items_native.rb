# frozen_string_literal: true
require_relative "alola_primary_v01_berry_fields_native"
require_relative "alola_primary_v01_berry_fields_items"

module AlolaPrimaryV01BerryFieldsItemsProbe
  C=BlueAlolaV01BerryFields
  G=BlueAlolaV01BerryFieldsItems
  P=AlolaPrimaryV01BerryFieldsProbe
  B=AlolaPrimaryV01Route2BeachProbe
  A=BlueAlolaFirstHauPrimary
  N=AlolaHomeNative
  Y=AlolaPrimaryV01SchoolyardProbe
  H=AlolaPrimaryV01HauProbe
  MAP=6034
  MARK="ALOLA_PRIMARY_V01_BERRY_FIELDS_PICKUPS_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_BERRY_FIELDS_PICKUPS_REOPEN_OK"
  ROWS={
    4=>[:SILVERPOWDER,[28,4],2,true],5=>[:BIGMUSHROOM,[3,24],2,true],
    6=>[:PARALYZEHEAL,[1,26],6,false],7=>[:REPEL,[22,24],6,false]
  }.freeze
  def self.walk(tag)
    File.readlines("Data/alola-primary-v01-berry-fields-items-#{tag}.csv",chomp:true).each do |line|
      d,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[id,x,y])
    end
  end
  def self.pickup(id,want)
    item,xy,d,visible=ROWS.fetch(id)
    from=[MAP,*xy]
    e=$game_map.events.fetch(id)
    A.need(A.position==from && N.idle? && e.character_name=="AlolaV01ItemBallKanto" &&
      (e.opacity>0)==visible && !$game_self_switches[[MAP,id,"A"]],"pickup graphic/position mismatch for #{item}")
    N.instance_variable_set(:@pickup_calls,[])
    N.instance_variable_set(:@pickup_messages,[])
    Y.action(id,d,from,from,d)
    A.need(N.instance_variable_get(:@pickup_calls)==[[item,want]] &&
      ($game_self_switches[[MAP,id,"A"]]==true)==want,"native pickup result mismatch for #{item}")
  ensure
    N.instance_variable_set(:@pickup_calls,nil)
    N.instance_variable_set(:@pickup_messages,nil)
  end
  def self.none(id,stand,face)
    A.need(A.position==[MAP,*stand] && N.idle? && $game_self_switches[[MAP,id,"A"]]==true,
      "claimed surface event position/receipt not restored")
    $game_player.turn_generic(face)
    A.need(!$game_player.check_event_trigger_there([0]),"claimed surface event remained interactive")
  end
  def self.each_item(first)
    ROWS.each do |id,(item,stand,face,_)|
      walk(id)
      if first
        if id==4
          original=$bag
          begin
            $bag=Marshal.load(Marshal.dump(original))
            A.need($bag.quantity(item).zero?,"full-pocket test expects unused Silver Powder")
            N.with_full_pocket(item) { pickup(id,false) }
          ensure
            $bag=original
          end
        end
        pickup(id,true)
      end
      none(id,stand,face)
    end
    walk(8)
    if first
      A.need(G.record.nil?,"sticker already recorded before Action")
      Y.action(8,8,[MAP,28,10],[MAP,28,10],8)
    end
    A.need(G.record && G.record["sticker"]==G::IDENTIFIER,"the Fields sticker was not awarded")
    none(8,[28,10],8)
    walk("return")
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"surface proof save outside QA")
    before=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid Fields surface fixture")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    AlolaIkiSeamSaveBoundary.install!
    Object.prepend(N::PickupMessages)
    G.define_singleton_method(:say) { |_| nil }
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    inv=C::B.inventory
    A.need(C.state && C.state["sitrus"] && !File.exist?("Data/Map6032.rxdata") &&
      ROWS.values.all? { |r| GameData::Item.exists?(r[0]) },"Fields surface prerequisites missing")
    if phase=="berry_fields_items_v01"
      A.need(A.position==B::R,"wrong Fields predecessor position")
      H.scene(fence) do
        P.walk("route-west-berry")
        Y.action(22,6,P::R,P::B,6)
        A.need($game_map.events.keys.sort==(1..8).to_a,"Fields house or surface event count changed")
        each_item(true)
      end
      expected=inv.dup
      ROWS.each_value { |r| expected[r[0]]=expected.fetch(r[0],0)+1 }
      A.need(C::B.inventory==expected && File.binread(slot)==before && Dir.empty?(fence) &&
        Game.save("File A",safe:true),"Fields pickups not unique or wrote outside QA")
      marker=MARK
    else
      A.need(phase=="berry_fields_items_v01_cold" && A.position==P::B,"Fields cold save not in the Fields")
      H.scene(fence) do
        each_item(false)
        P.leave
      end
      A.need(A.position==P::R && C::B.inventory==inv && Dir.empty?(fence) && File.binread(slot)==before,
        "Fields cold interaction duplicated the items or changed the save")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6011,1].join(","))
    puts marker
  end
end
