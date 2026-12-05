# Read the restored engine after the exact earlier green visual test.
require "json"
module BlueBedeRuntimeData
  PROOF=BlueGalarBedeFieldProbe
  TYPE=:BLUE_QA_GALAR_BEDE_MINE
  KEY=[TYPE,"Bede",0].freeze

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
    exp=JSON.parse(File.binread(File.join(profile,"moves-and-party.json")))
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
      bmp=Bitmap.new(front)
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
    File.write(File.join(profile,"runtime-data-result.json"), JSON.generate({"nonce"=>ENV.fetch("BLUE_GALAR_BEDE_NONCE"),
              "moves"=>7,"party"=>party,"front"=>size}))
  end
end
