module BlueGalarG02NativeCatalog
  TYPE_NAMES=[:BLUE_GALAR_R02_YOUNGSTER,:BLUE_GALAR_R02_LASS,:BLUE_GALAR_R02_HOP].freeze
  ITEM_NAMES=[:BLUE_GALAR_ENDORSEMENT,:BLUE_GALAR_WISHINGSTAR,:BLUE_GALAR_DYNAMAXBAND,
              :BLUE_GALAR_TM_PAYBACK,:BLUE_GALAR_TM_PSYCHOCUT].freeze
  WOOL=[:WOOLOO,6,[:TACKLE,:GROWL]].freeze
  ROOK=[:ROOKIDEE,5,[:LEER,:PECK]].freeze
  TRAINERS={
    [TYPE_NAMES[0],"Jake",0]=>[360,[[:SKWOVET,6,[:TACKLE,:TAILWHIP]]]],
    [TYPE_NAMES[1],"Lauren",0]=>[504,[[:CHEWTLE,6,[:TACKLE]]]],
    [TYPE_NAMES[0],"Benjamin",0]=>[420,[[:BLIPBUG,5,[:STRUGGLEBUG]],[:NICKIT,7,[:TAILWHIP,:QUICKATTACK]]]],
    [TYPE_NAMES[2],"Hop",0]=>[640,[WOOL,ROOK,[:SOBBLE,8,[:POUND,:GROWL,:WATERGUN]]]],
    [TYPE_NAMES[2],"Hop",1]=>[640,[WOOL,ROOK,[:GROOKEY,8,[:SCRATCH,:GROWL,:BRANCHPOKE]]]],
    [TYPE_NAMES[2],"Hop",2]=>[640,[WOOL,ROOK,[:SCORBUNNY,8,[:TACKLE,:GROWL,:EMBER]]]]
  }.freeze
  def self.assert(ok,msg)
    raise "Galar native catalog: #{msg}" unless ok
  end
  def self.compile!
    assert(ENV["GITHUB_ACTIONS"]=="true" && ENV["BLUE_GALAR_L_MODE"]=="compile",
           "attempt outside the hosted compile phase")
    paths=Compiler.get_all_pbs_files_to_compile
    add={
      GameData::TrainerType=>["trainer_types_galar_motostoke.txt",BlueGalarMotostokeNativeRoster::TYPES],
      GameData::Trainer=>["trainers_galar_motostoke.txt",BlueGalarMotostokeNativeRoster::ROWS.keys],
      GameData::Item=>["items_galar_motostoke.txt",[:BLUE_GALAR_LEON_LEAGUE_CARD]]
    }
    sets=[
      [GameData::TrainerType,paths.fetch(:TrainerType)[1],:compile_trainer_types,
       "trainer_types_galar_route02.txt",TYPE_NAMES],
      [GameData::Trainer,paths.fetch(:Trainer)[1],:compile_trainers,
       "trainers_galar_route02.txt",TRAINERS.keys],
      [GameData::Item,paths.fetch(:Item)[1],:compile_items,
       "items_galar_route02.txt",ITEM_NAMES]
    ]
    check_path=proc{|file,suffix| File.basename(file)==suffix }
    baseline={}
    sets.each do |cls,files,method,leaf,ids|
      ext_leaf,ext_ids=add.fetch(cls)
      candidate,original=files.partition{|f|[leaf,ext_leaf].include?(File.basename(f))}
      assert(candidate.map{|f|File.basename(f)}.sort==[leaf,ext_leaf].sort && !original.empty?,"untrusted Galar PBS inputs #{leaf}")
      ids=ids+ext_ids
      Compiler.send(method,*original)
      baseline[cls]=cls::DATA.to_h{|key,obj|[key,Marshal.dump(obj)]}
      assert((baseline[cls].keys&ids).empty?,"existing PBS key collides #{leaf}")
    end
    sets.each do |cls,files,method,leaf,ids|
      ids=ids+add.fetch(cls)[1]
      Compiler.send(method,*files)
      keep=baseline.fetch(cls)
      assert(keep.all?{|k,v| cls::DATA.key?(k) && Marshal.dump(cls::DATA.fetch(k))==v},
             "stock or first Hop entry changed #{leaf}")
      assert((cls::DATA.keys - keep.keys).sort_by(&:to_s)==ids.sort_by(&:to_s),"unexpected compiled keys #{leaf}")
    end
    verify_live!(instantiate:false)
  end
  def self.verify_live!(instantiate:true)
    TRAINERS.each do |(kind,name,variant),(money,expected)|
      src=GameData::Trainer.try_get(kind,name,variant)
      assert(src && src.items.empty?,"absent native party #{[kind,name,variant]}")
      authored=src.pokemon.map{|x|x.values_at(:species,:level,:moves)}
      type=GameData::TrainerType.try_get(kind)
      assert(authored==expected && type && type.base_money*expected.map{|x|x[1]}.max==money,
             "wrong compiled team or unscaled payout #{kind}/#{name}/#{variant}")
      next unless instantiate
      assert($player,"native trainer creation must follow actual title Continue")
      mon=src.to_trainer
      actual=mon.party.map{|x|[x.species,x.level,x.moves.map(&:id)]}
      assert(actual==expected && mon.trainer_type==kind && mon.base_money*mon.party.map(&:level).max==money,
             "wrong real stock trainer build or unscaled payout #{kind}/#{name}/#{variant}")
    end
    teach={BLUE_GALAR_TM_PAYBACK: :PAYBACK,BLUE_GALAR_TM_PSYCHOCUT: :PSYCHOCUT,
      TM57: :CHARGEBEAM,TM66: :PAYBACK,TM69: :ROCKPOLISH}
    teach.each do |key,move|
      item=GameData::Item.try_get(key)
      assert(item && item.move==move,"stock or Galar TM alias changed #{key}")
    end
    ITEM_NAMES.first(3).each do |id|
      item=GameData::Item.try_get(id)
      assert(item && !item.consumable,"missing sticky story item #{id}")
    end
    assert(!GameData::Item.get(:BLUE_GALAR_TM_PAYBACK).consumable &&
           !GameData::Item.get(:BLUE_GALAR_TM_PSYCHOCUT).consumable,"Galar TMs must be reusable")
    BlueGalarMotostokeNativeRoster.verify!(instantiate:instantiate)
    true
  end
end

module BlueGalarMotostokeNativeRoster
  TYPES=[:BLUE_GALAR_BUDEW_YELL_A,:BLUE_GALAR_BUDEW_YELL_B,:BLUE_GALAR_BUDEW_HOP_ALLY].freeze
  BASE=[[:WOOLOO,10,0,[:TACKLE,:GROWL,:DEFENSECURL]],[:ROOKIDEE,11,0,[:PECK,:LEER]]].freeze
  ROWS={
    [TYPES[0],"Recruta",0]=>[[:ZIGZAGOON,9,1,nil]],
    [TYPES[1],"Recruta",0]=>[[:NICKIT,9,0,nil]],
    [TYPES[0],"Recruta",1]=>[[:ZIGZAGOON,9,1,nil]],
    [TYPES[1],"Recruta",1]=>[[:NICKIT,9,0,nil]],
    [TYPES[2],"Hop",0]=>BASE+[[:SOBBLE,12,0,[:POUND,:GROWL,:WATERGUN,:BIND]]],
    [TYPES[2],"Hop",1]=>BASE+[[:GROOKEY,12,0,[:SCRATCH,:GROWL,:BRANCHPOKE,:TAUNT]]],
    [TYPES[2],"Hop",2]=>BASE+[[:SCORBUNNY,12,0,[:TACKLE,:GROWL,:EMBER,:QUICKATTACK]]]
  }.freeze

  def self.verify!(instantiate:)
    check=BlueGalarG02NativeCatalog.method(:assert)
    card=GameData::Item.try_get(:BLUE_GALAR_LEON_LEAGUE_CARD)
    check.call(card && [nil,:NONE].include?(card.move) && !card.is_machine? && card.bag_pocket==8 && card.is_key_item? && !card.consumable,
               "wrong native auxiliary League Card")
    TYPES.each{|kind|check.call(GameData::TrainerType.get(kind).base_money==80,"bad scoped Motostoke base money")}
    ROWS.each do |(kind,name,version),expected|
      src=GameData::Trainer.try_get(kind,name,version)
      check.call(src && src.items.empty? && src.pokemon.length==expected.length,"missing Motostoke native #{kind}/#{version}")
      authored=src.pokemon.map{|p|[p[:species],p[:level],p[:form].to_i,p[:moves]]}
      check.call(authored.zip(expected).all?{|a,b|a.first(3)==b.first(3) && (b[3].nil? ? (a[3].nil?||a[3].empty?) : a[3]==b[3])},
                 "bad trainer PBS or unverified authored Yell moves")
      next unless instantiate
      check.call($player,"need actual Continue before native roster creation")
      actual=src.to_trainer
      matches=actual.party.zip(expected).all? do |m,ex|
        [m.species,m.level,m.form]==ex.first(3) && (ex[3] ? m.moves.map(&:id)==ex[3] : !m.moves.empty?)
      end
      check.call(actual.trainer_type==kind && actual.party.length==expected.length && matches,
                 "native form, level, team formation, or exact ally moves differ")
    end
    true
  end
end
