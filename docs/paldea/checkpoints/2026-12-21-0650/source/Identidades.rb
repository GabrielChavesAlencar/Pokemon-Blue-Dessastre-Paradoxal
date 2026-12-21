module PaldeaIdentidadesProgramadas
  STAGE = {
    tas: [:PALDEA_QA_MONTENEVERA_TAS, "Tas", 0],
    lani: [:PALDEA_QA_MONTENEVERA_LANI, "Lani", 1],
    sledge: [:PALDEA_QA_MONTENEVERA_MC_SLEDGE, "MC Sledge", 0]
  }.transform_values(&:freeze).freeze
  FINALE = {
    clavell: [:PALDEA_QA_STAR_CLAVELL, "Clavell", 0],
    penny: [:PALDEA_QA_STAR_PENNY, "Penny", 1]
  }.transform_values(&:freeze).freeze
  # Only this table may supply sprites without resolving a default or a similar
  # trainer. The packaged audit contains no positively reviewed files for them.
  PORTRAITS = {}.freeze
  FLAG = "PaldeaVerifiedActorType".freeze

  def self.register(row, money: 0)
    return nil unless row
    type, name, gender = row
    existing = GameData::TrainerType.try_get(type)
    if existing
      return existing.flags.include?(FLAG) ? type : nil
    end
    GameData::TrainerType.register(id:type, real_name:name, gender:gender, base_money:money,
                                   skill_level:100, flags:[FLAG])
    type
  end

  module Portraits
    def front_sprite_filename(type)
      return super unless PaldeaIdentidadesProgramadas.owned_type?(type)
      PaldeaIdentidadesProgramadas.portrait(type, :front)
    end

    def back_sprite_filename(type)
      return super unless PaldeaIdentidadesProgramadas.owned_type?(type)
      PaldeaIdentidadesProgramadas.portrait(type, :back)
    end
  end

  def self.owned_type?(type)
    item = GameData::TrainerType.try_get(type)
    item && item.flags.include?(FLAG)
  end

  def self.portrait(type, pose)
    spec = PORTRAITS[[type,pose]]
    return nil unless spec && @crypto
    path, pin = spec
    PaldeaAndroidDisposableProfile.verify!(path, pin, @crypto, 4_000_000)
    path
  rescue StandardError
    nil
  end

  def self.install!(crypto)
    return false unless BlueKalosAndroidBoot.owned? && crypto.respond_to?(:sha256)
    @crypto = crypto
    owner = GameData::TrainerType.singleton_class
    owner.prepend(Portraits) unless owner.ancestors.include?(Portraits)
    true
  end
end
