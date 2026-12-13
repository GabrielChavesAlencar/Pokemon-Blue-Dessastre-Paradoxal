# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_totem_native"
require_relative "alola_primary_v01_verdant_reward"

module AlolaPrimaryV01VerdantRewardProbe
  R=BlueAlolaV01VerdantReward
  C=BlueAlolaV01VerdantChamber
  P=AlolaPrimaryV01VerdantChamberProbe
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  Y=AlolaPrimaryV01SchoolyardProbe
  N=AlolaHomeNative
  MARK="ALOLA_PRIMARY_V01_VERDANT_REWARD_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_VERDANT_REWARD_REOPEN_OK"

  def self.act(want)
    Y.action(R::ID,8,R::AT,R::AT,8)
    A.need(R.outcome==want,"Ilima expected #{want}, got #{R.outcome.inspect}")
  end

  def self.walk(tag)
    File.readlines("Data/alola-primary-v01-verdant-reward-#{tag}.csv",chomp:true).each do |line|
      dir,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(dir,[id,x,y])
    end
  end

  def self.with_full_bag
    original=$bag
    sizes=Settings::BAG_MAX_POCKET_SIZE
    $bag=Marshal.load(Marshal.dump(original))
    pocket=GameData::Item.get(R::BALL).pocket
    cap=Settings::BAG_MAX_PER_SLOT
    missing=cap-$bag.quantity(R::BALL)
    A.need(missing>=0 && (missing.zero? || $bag.add(R::BALL,missing)),"cannot fill scratch Great Ball stack")
    slots=$bag.instance_variable_get(:@pockets).fetch(pocket)
    A.need(slots.is_a?(Array) && !slots.empty? && $bag.quantity(R::BALL)==cap,"unexpected Poké Ball pocket")
    limits=sizes.dup
    limits[pocket-1]=slots.length
    Settings.send(:remove_const,:BAG_MAX_POCKET_SIZE)
    Settings.const_set(:BAG_MAX_POCKET_SIZE,limits.freeze)
    A.need(!$bag.can_add?(R::BALL,R::COUNT),"cloned bag is not full")
    yield
  ensure
    $bag=original
    if sizes && !Settings::BAG_MAX_POCKET_SIZE.equal?(sizes)
      Settings.send(:remove_const,:BAG_MAX_POCKET_SIZE)
      Settings.const_set(:BAG_MAX_POCKET_SIZE,sizes)
    end
  end

  def self.injure(mon)
    mon.hp=1
    mon.status=:POISON
    mon.moves.first.pp=0
  end

  def self.condition(mon)
    [mon.hp,mon.status,mon.moves.map(&:pp)]
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Ilima save outside QA")
    bytes=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Ilima predecessor invalid")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    A.need(C.chamber? && R.state && !File.exist?("Data/Map6012.rxdata"),"Ilima needs native Totem proof and sealed Route 3")
    AlolaIkiSeamSaveBoundary.install!
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    lines=[]
    R.define_singleton_method(:say) { |line| lines << line }
    inventory=R::INV.inventory
    mon=$player.party.first
    A.need(mon && mon.totalhp>1 && mon.moves.first && mon.moves.first.total_pp>0,"fixture needs an owned Pokémon and move")
    if phase=="verdant_reward_v01"
      A.need(A.position==R::T::AT && !R.state["claimed"] && !inventory.key?(R::CRYSTAL),
        "reward must start from the untouched native Totem victory")
      H.scene(fence) do
        A.need(R.play==:unavailable,"reward accepted a direct call")
        walk("ilima")
        owner=$PokemonGlobal.instance_variable_get(R::T::FIELD)
        begin
          $PokemonGlobal.instance_variable_set(R::T::FIELD,nil)
          act(:unavailable)
          A.need(lines.empty? && R::INV.inventory==inventory,"Ilima bypassed Totem win")
        ensure
          $PokemonGlobal.instance_variable_set(R::T::FIELD,owner)
        end
        injure(mon)
        dirty=condition(mon)
        with_full_bag do
          full=R::INV.inventory
          act(:bag_full)
          A.need(!R.state["claimed"] && R::T.state["won"] && R::INV.inventory==full && condition(mon)==dirty,
            "full bag consumed the reward, healed early or changed the Totem win")
        end
        act(:granted)
        A.need(mon.hp==mon.totalhp && mon.status==:NONE && mon.moves.all? { |m| m.pp==m.total_pp },
          "Ilima did not restore HP, status and PP")
        target=inventory.merge(R::CRYSTAL=>1,R::BALL=>inventory.fetch(R::BALL,0)+R::COUNT)
        A.need(R::INV.inventory==target && R.state["claimed"] && lines.count { |s| s.include?("Normalium Z") }==1,
          "reward was not exactly one crystal and ten Great Balls")
        injure(mon)
        dirty=condition(mon)
        act(:already_granted)
        A.need(R::INV.inventory==target && condition(mon)==dirty,"reward duplicated an item or healing")
        $player.heal_party
      end
      A.need(File.binread(slot)==bytes && Dir.empty?(fence) && Game.save("File A",safe:true),"reward wrote the wrong save")
      marker=MARK
    else
      A.need(phase=="verdant_reward_v01_cold" && A.position==R::AT && R.state["claimed"] &&
        inventory.fetch(R::CRYSTAL,0)==1,"reward did not survive a cold reopen")
      condition_before=condition(mon)
      H.scene(fence) do
        act(:already_granted)
        walk("pedestal")
        P.walk("out")
        P.leave
      end
      A.need(A.position==P::FRONT && R.state["claimed"] && lines.empty? && R::INV.inventory==inventory &&
        condition(mon)==condition_before && File.binread(slot)==bytes && Dir.empty?(fence),
        "reopened reward repeated or changed the proved return")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,C::MAP,1].join(","))
    puts marker
  end
end
