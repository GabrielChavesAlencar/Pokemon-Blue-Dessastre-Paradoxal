# frozen_string_literal: true
require_relative "alola_primary_v01_hauoli_battles_native"
require_relative "alola_primary_v01_hauoli_north"

module AlolaPrimaryV01HauoliNorthProbe
  R=BlueAlolaV01HauoliNorth
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  N=AlolaHomeNative
  Y=AlolaPrimaryV01SchoolyardProbe
  B=BlueAlolaPrimaryHalaHandoff::REWARD
  AT=[6001,11,1].freeze
  MARK="ALOLA_PRIMARY_V01_HAUOLI_NORTH_REVIVES_TAUROS_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_HAUOLI_NORTH_REOPEN_OK"

  def self.walk(tag)
    File.readlines("Data/alola-primary-v01-hauoli-north-#{tag}.csv",chomp:true).each do |line|
      d,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[id,x,y])
    end
  end
  def self.act(id,result)
    row=R::ROWS.fetch(id)
    at=[6001,*row[2]]
    Y.action(id,row[3],at,at,row[3])
    A.need(R.outcome==result,"Hauoli north expected #{result}, got #{R.outcome.inspect}")
  end
  def self.open?
    $game_player.passable?(11,4,8)
  end
  def self.port_sealed?
    A.position==AT && !$game_player.passable?(11,1,8) && !File.exist?("Data/Map6011.rxdata")
  end

  # Preserve the starter's authentic starter/quest inventory in the full-bag
  # branch. An empty replacement removes key items that authenticate arrival.
  def self.with_full_revive_pocket
    original=$bag
    sizes=Settings::BAG_MAX_POCKET_SIZE
    $bag=Marshal.load(Marshal.dump(original))
    pocket=GameData::Item.get(R::GIFT).pocket
    cap=Settings::BAG_MAX_PER_SLOT
    missing=cap-$bag.quantity(R::GIFT)
    A.need(missing>=0 && (missing.zero? || $bag.add(R::GIFT,missing)),"cannot fill cloned Revive stack")
    slots=$bag.instance_variable_get(:@pockets).fetch(pocket)
    A.need(slots.is_a?(Array) && !slots.empty? && $bag.quantity(R::GIFT)==cap,"fixture pocket structure changed")
    limits=sizes.dup
    limits[pocket-1]=slots.length
    Settings.send(:remove_const,:BAG_MAX_POCKET_SIZE)
    Settings.const_set(:BAG_MAX_POCKET_SIZE,limits.freeze)
    A.need(R.state && !$bag.can_add?(R::GIFT,R::COUNT),"full pocket must retain all route ownership proofs")
    yield cap
  ensure
    $bag=original
    if sizes && Settings::BAG_MAX_POCKET_SIZE!=sizes
      Settings.send(:remove_const,:BAG_MAX_POCKET_SIZE)
      Settings.const_set(:BAG_MAX_POCKET_SIZE,sizes)
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"north save outside QA")
    prior=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"north save invalid")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    AlolaIkiSeamSaveBoundary.install!
    lines=[]
    horns=false
    R.define_singleton_method(:say) { |line| lines << line }
    R.define_singleton_method(:horns?) { horns }
    A.need(!File.exist?("Data/Map6011.rxdata") && R.state,"north has no verified battle predecessor or Route2 is present")
    bag_before=B.inventory
    if phase=="hauoli_north_v01"
      A.need(A.position==[6001,32,23] && R.state["cues"].empty?,"north story started outside Ilima's verified save")
      H.scene(box) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        walk("ilima-lillie")
        field=R::B::FIELD
        honest=$PokemonGlobal.instance_variable_get(field)
        $PokemonGlobal.instance_variable_set(field,nil)
        act(11,:unavailable)
        A.need(lines.empty? && bag_before==B.inventory,"Lillie gift bypassed Ilima")
        $PokemonGlobal.instance_variable_set(field,honest)
        with_full_revive_pocket do |capacity|
          act(11,:bag_full)
          A.need($bag.quantity(R::GIFT)==capacity && !R.state["gift"],"full bag consumed the gift")
        end
        walk("lillie-tauros")
        act(13,:not_yet)
        A.need(!open? && !R.ready?,"Tauros opened without Hala")
        walk("tauros-lillie")
        walk("lillie-hala")
        act(12,:recorded)
        walk("hala-tauros")
        act(13,:declined)
        A.need(!open? && !R.ready?,"refusal removed Tauros")
        horns=true
        act(13,:cleared)
        A.need(open? && R.ready? && !R.state["gift"] &&
          [$game_map.events[13].x,$game_map.events[13].y]==[10,3],"Tauros did not physically leave or required bag space")
        N.step(8,[6001,11,3])
        walk("tauros-north")
        A.need(port_sealed?,"Route2 opened before its own proof")
        walk("north-lillie")
        act(11,:granted)
        act(11,:already_given)
        A.need(B.inventory==bag_before.merge(R::GIFT=>bag_before.fetch(R::GIFT,0)+R::COUNT),
          "Revives were not granted exactly once")
        walk("lillie-tauros")
        N.step(8,[6001,11,3])
        walk("tauros-north")
      end
      A.need(R.ready? && port_sealed? && File.binread(slot)==prior && Dir.empty?(box) &&
        Game.save("File A",safe:true),"north persistence wrote outside QA")
      marker=MARK
    else
      A.need(phase=="hauoli_north_v01_cold" && R.ready? && open? && R.state["gift"] && port_sealed?,
        "north story, Revives or Route2 fence lost after reopen")
      H.scene(box) do
        walk("north-lillie")
        act(11,:already_given)
      end
      A.need(lines.empty? && B.inventory==bag_before && File.binread(slot)==prior && Dir.empty?(box),
        "cold checkpoint duplicated the gift or wrote the save")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,A.position[0],1].join(","))
    puts marker
  end
end
