# Galar Route 8, original Sword/Shield campaign opponent roster.
# Observed in retail playthrough https://www.youtube.com/watch?v=BRWtsgzgO-E
# and cross-checked against https://www.serebii.net/pokearth/galar/route8.shtml
# and https://bulbapedia.bulbagarden.net/wiki/Galar_Route_8#Trainers.
# Data and call plan only: no automatic registration, battle or map events.
module BlueGalarRoute8Trainers
  MAP = 7018
  TYPES = {
    BLUE_GALAR_R08_DOCTOR: ["Médica", 1, 120],
    BLUE_GALAR_R08_BACKPACKER: ["Mochileira", 1, 72],
    BLUE_GALAR_R08_MUSICIAN: ["Músico", 0, 64],
    BLUE_GALAR_R08_OFFICE_M: ["Funcionário", 0, 90],
    BLUE_GALAR_R08_OFFICE_F: ["Funcionária", 1, 90],
    BLUE_GALAR_R08_POLICE: ["Policial", 0, 120]
  }.transform_values(&:freeze).freeze

  PARTIES = {
    joanna: [:BLUE_GALAR_R08_DOCTOR, "Joanna", [[:ROSELIA,36,1],[:HATTREM,36,1]]],
    barbara: [:BLUE_GALAR_R08_BACKPACKER,"Barbara",[[:DREEPY,36,1],[:VULLABY,37,1]]],
    charles: [:BLUE_GALAR_R08_MUSICIAN,"Charles",[[:TOGEDEMARU,37,0]]],
    jordan: [:BLUE_GALAR_R08_OFFICE_M,"Jordan",[[:EXCADRILL,36,0],[:LUCARIO,37,0]]],
    alison: [:BLUE_GALAR_R08_OFFICE_F,"Alison",[[:HIPPOWDON,36,1],[:PERRSERKER,37,1]]],
    bobby: [:BLUE_GALAR_R08_POLICE,"Bobby",[[:ARCANINE,37,0],[:BOLTUND,37,0]]]
  }.transform_values do |type,name,party|
    [[type,name.freeze,0].freeze,party.each(&:freeze).freeze].freeze
  end.freeze
  CONTACTS = {
    joanna: [:scrub,"1v1",[:joanna],4320],
    barbara: [:scrub,"1v1",[:barbara],2664],
    charles: [:scrub,"1v1",[:charles],2368],
    colleagues: [:scrub,"2v2",[:jordan,:alison],6660],
    bobby: [:frost,"1v1",[:bobby],4440]
  }.transform_values { |zone,size,roles,reward| [zone,size.freeze,roles.freeze,reward].freeze }.freeze
  # No actor or stance IDs here. Future signed native event evidence must prove
  # the zone and contact; single Jordan and Alison triggers are not valid.
  def self.plan(map:, zone:, contact:)
    return nil unless map == MAP
    row = CONTACTS[contact]
    return nil unless row && row[0] == zone
    {size:row[1], opponents:row[2].map{|role|PARTIES.fetch(role)[0]}.freeze,
     reward_original:row[3], can_start:false}.freeze
  end
end
