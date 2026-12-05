# Read the restored engine after the exact earlier green visual test.
module BlueBedeRuntimeData
  PROOF=BlueGalarBedeFieldProbe
  TYPE=:BLUE_QA_GALAR_BEDE_MINE
  KEY=[TYPE,"Bede",0].freeze

  WIRE="BLUE-BEDE-1".freeze
  MOVE_IDS=%w[CONFUSION DISARMINGVOICE ENDEAVOR POUND PSYBEAM ROUND TICKLE].freeze
  FIELD_TYPES=%w[name type category power accuracy pp priority target function flags effect].freeze
  INTS=%w[category power accuracy pp priority effect].freeze
  LABEL=/\A[A-Za-z][A-Za-z .'-]{0,39}\z/
  TAG=/\A[A-Za-z0-9_]{1,80}\z/

  def self.numeric(text)
    PROOF.need(/\A-?(0|[1-9][0-9]{0,3})\z/.match?(text),"bad Bede numeric record")
    text.to_i
  end

  def self.names(text,empty=false)
    return [] if empty && text.empty?
    out=text.split(",",-1)
    PROOF.need(out.length.between?(1,30) && out.uniq==out && out.all? { |word| TAG.match?(word) },
               "bad Bede symbol list")
    out
  end

  def self.read_expectations(raw)
    PROOF.need(raw.bytesize.between?(100,6000) && raw.ascii_only? &&
               /\A[ -~\t\n]+\n\z/.match?(raw),"bad Bede wire text")
    rows=raw.split("\n",-1)
    PROOF.need(rows.size==12 && rows.shift==WIRE && rows.pop=="","bad Bede wire framing")
    moves={}
    rows.shift(7).each do |line|
      kind,id,*cells=line.split("\t",-1)
      PROOF.need(kind=="MOVE" && MOVE_IDS.include?(id) && !moves.key?(id) &&
                 cells.size==FIELD_TYPES.size,"bad Bede move row")
      moves[id]=FIELD_TYPES.zip(cells).to_h.transform_keys(&:to_s)
      moves[id].each do |property,value|
        moves[id][property]=case
        when INTS.include?(property) then numeric(value)
        when property=="flags" then names(value,true)
        when property=="name"
          PROOF.need(LABEL.match?(value),"bad Bede move label")
          value
        else
          PROOF.need(TAG.match?(value),"bad Bede move identifier")
          value
        end
      end
    end
    PROOF.need(moves.keys.sort==MOVE_IDS,"Bede move IDs differ")
    party=rows.map do |line|
      vals=line.split("\t",-1)
      PROOF.need(vals.size==5 && vals[0]=="MON" && TAG.match?(vals[1]),"bad Bede party wire row")
      ms=names(vals[4])
      PROOF.need(ms.length.between?(1,4) && ms.all? { |m| MOVE_IDS.include?(m) },"bad Bede party move key")
      [vals[1],numeric(vals[2]),numeric(vals[3]),ms]
    end
    {"moves"=>moves,"party"=>party}
  end

  def self.result(nonce,party,size)
    PROOF.need(/\A[0-9a-f]{24}\z/.match?(nonce),"bad Bede output nonce")
    lines=[["BLUE-BEDE-RESULT-1",nonce,7,*size]]
    party.each { |id,lv,sex,ms| lines<<["MON",id,lv,sex,ms.join(",")] }
    lines.map { |r| r.join("\t")+"\n" }.join
  end

  def self.fields(move)
    {"name"=>move.real_name,"type"=>move.type.to_s,"category"=>move.category,"power"=>move.power,
     "accuracy"=>move.accuracy,"pp"=>move.total_pp,"priority"=>move.priority,"target"=>move.target.to_s,
     "function"=>move.function_code,"flags"=>move.flags.sort,"effect"=>move.effect_chance}
  end

  def self.run
    profile=File.realpath(ENV.fetch("BLUE_GALAR_BEDE_PROFILE"))
    save=File.realpath(File.join(profile,"saves"))
    b=$game_map.events.fetch(1)
    PROOF.need(SaveData::SAVE_DIR==save && Dir.empty?(save) && PROOF.idle? &&
               $game_map.map_id==7026 && [b.x,b.y]==PROOF::BODY &&
               !b.starting && b.list.map { |op| op.code }==[0],"owned visual or fenced save invariant changed")
    exp=read_expectations(File.binread(File.join(profile,"moves-and-party.tsv")))
    moves=exp.fetch("moves")
    PROOF.need(moves.keys.sort==%w[CONFUSION DISARMINGVOICE ENDEAVOR POUND PSYBEAM ROUND TICKLE],"move IDs differ")
    moves.each do |key,row|
      real=fields(GameData::Move.get(key.to_sym))
      PROOF.need(real==row,"restored GameData #{key}: expected #{row.inspect}; got #{real.inspect}")
    end
    rows=exp.fetch("party")
    PROOF.need(rows.map { |row| row[0,3] }==[["SOLOSIS",13,0],["GOTHITA",15,1],["HATENNA",16,1]],
               "wrong Bede phase")
    t=GameData::TrainerType::DATA
    f=GameData::Trainer::DATA
    PROOF.need(!t.key?(TYPE) && !f.keys.any? { |k| k[0]==TYPE },"ephemeral trainer ID conflicts")
    before=Marshal.dump([$game_switches,$game_variables,$game_self_switches,$player.party])
    save_count=$game_system.save_count
    begin
      GameData::TrainerType.register(id:TYPE,real_name:"Pokémon Trainer",gender:0,base_money:0)
      roster=rows.map { |id,level,gender,ms| {species:id.to_sym,level:level,gender:gender,moves:ms.map(&:to_sym)} }
      GameData::Trainer.register(id:KEY,trainer_type:TYPE,real_name:"Bede",version:0,pokemon:roster,items:[])
      trainer=GameData::Trainer.get(TYPE,"Bede",0).to_trainer
      party=trainer.party.map { |p| [p.species.to_s,p.level,p.gender,p.moves.map { |m| m.id.to_s }] }
      PROOF.need(trainer.name=="Bede" && trainer.items.empty? && party==rows &&
                 trainer.party.all? { |p| p.item.nil? && p.form==0 },"actual loaded Bede party differs: #{party.inspect}")
      front=GameData::TrainerType.front_sprite_filename(TYPE)
      PROOF.need(front=="Graphics/Trainers/#{TYPE}","wrong credited battle art path")
      bmp=Bitmap.new(front+".png")
      begin
        size=[bmp.width,bmp.height]
        PROOF.need(size==[80,80],"credited Bede front dimensions differ")
      ensure
        bmp.dispose
      end
    ensure
      t.delete(TYPE)
      f.delete(KEY)
    end
    PROOF.need(!t.key?(TYPE) && !f.key?(KEY) && PROOF.idle? && !b.starting &&
               Marshal.dump([$game_switches,$game_variables,$game_self_switches,$player.party])==before &&
               $game_system.save_count==save_count && Dir.empty?(save),"run changed story, player, save or registry")
    File.binwrite(File.join(profile,"runtime-data-result.tsv"), result(ENV.fetch("BLUE_GALAR_BEDE_NONCE"),party,size))
  end
end
