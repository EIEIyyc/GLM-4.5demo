import re
import json
import time
from zai import ZhipuAiClient

API_KEY = "e640c9443cfb4648b4965b41bfd6e7f9.H5k00W5dhntLeE3N"
def parse_rhetoric_data(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 按空行分割修辞
    sections = re.split(r'\n\s*\n+', content.strip())
    rhetoric_data = []
    
    for section in sections:
        if not section.strip():
            continue
            
        lines = section.strip().split('\n')
        if not lines or not lines[0].startswith('#'):
            continue   
        # 提取修辞名称
        title_line = lines[0]
        rhetoric_name = re.sub(r'^#\*?\s*', '', title_line)
        rhetoric_name = re.sub(r'\s+[a-zA-Z\u00C0-\u017F]+.*$', '', rhetoric_name)
        rhetoric_name = rhetoric_name.strip()
        
        definition = ""
        examples = []
        
        for line in lines[1:]:
            line = line.strip()
            if line.startswith('[定义]'):
                definition = line[4:].strip()
            elif line.startswith('[ 定义]'):
                definition = line[5:].strip()
            elif line.startswith('[ 定 义]'): 
                definition = line[6:].strip()
            elif line.startswith('定义'):
                definition = line[2:].strip()
            elif line.startswith('例') and ('：' in line or ':' in line):
                examples.append(line)
              
        if rhetoric_name and definition:
            rhetoric_data.append({
                'name': rhetoric_name,
                'definition': definition,
                'examples': examples[:5],
                'full_content': section
            })
    return rhetoric_data
    
class GLM45RhetoricGenerator:
    def __init__(self, api_key):
        self.client = ZhipuAiClient(api_key=api_key)
        self.model = "glm-4.5"
    
    def generate_rhetoric_sentences(self, rhetoric_info):
        """使用GLM-4.5分析修辞并生成句子"""
        prompt = f"""你是一位中文修辞学专家。请根据以下修辞手法的信息，生成50个包含该修辞的不同的句子。

        修辞名称：{rhetoric_info['name']}
        定义：{rhetoric_info['definition']}

        例释参考：
        {chr(10).join(rhetoric_info['examples'][:3])}

        要求：
        1. 生成50条不同的句子，每个句子都明确运用了"{rhetoric_info['name']}"这种修辞手法；
        2. 句子的用词可以用复杂一点的词语，但句子不能少于25个字（25-50字），确保表达完整丰富；
        3. 句子之间必须有多样性，句式多样，内容不能重复，要涵盖不同主题和场景（如：自然风景、人物情感、社会现象、历史事件、日常生活等）；
        4. 尽量避免重复使用相同的词汇、短语和句式结构，确保每个句子都有独特性；
        5. 生成的句子不能与例释中的句子相同；
        6. 对每个句子简要说明其修辞效果；

        请按照以下JSON格式输出：
        {{
            "sentences": [
                {{
                    "sentence": "句子内容",
                    "explanation": "对该句子运用{rhetoric_info['name']}修辞的简要说明"
                }}
            ]
        }}

        只返回JSON格式的结果，不要其他说明文字。"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                thinking={
                    "type": "disabled",    # 禁用深度思考模式
                },
                stream=True,              # 启用流式输出
                max_tokens=4096,          # 最大输出tokens
                temperature=0.7           # 控制输出的随机性
            )
            # 收集完整回复
            full_response = ""
            for chunk in response:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    full_response += content
            # 清理回复
            cleaned_response = full_response.strip()
                    
            result_json = json.loads(cleaned_response)
            sentences = result_json.get('sentences', [])
            return sentences  
             
        except Exception as e:
            print(f"\n调用失败: {e}")
            return []

def main():
    # 提取修辞
    rhetoric_data = parse_rhetoric_data('修辞.txt')
    print(f"解析到 {len(rhetoric_data)} 种修辞手法")
    
    print("\n处理模式选择:")
    print("1：只处理前几个修辞")
    print("2：处理全部修辞")
    
    try:
        choice = input("\n输入1/2： ").strip()
        
        if choice == "1":
            test_data = rhetoric_data[:1]
        else:
            test_data = rhetoric_data
        
        print("\n将要处理的修辞:")
        for i, rhetoric in enumerate(test_data):
            print(f"  {i+1}. {rhetoric['name']}")
        
        # 初始化生成器
        generator = GLM45RhetoricGenerator(API_KEY)
        
        all_sentences = []
        processed_count = 0
        
        print(f"\n开始处理 {len(test_data)} 种修辞...")
        print("=" * 60)
        
        for i, rhetoric in enumerate(test_data):
            print(f"\n处理第 {i+1}/{len(test_data)} 种修辞: {rhetoric['name']}")
            
            sentences = generator.generate_rhetoric_sentences(rhetoric)
            
            if sentences:
                lengths = [len(s.get('sentence', '')) for s in sentences]
                avg_length = sum(lengths) / len(lengths)
                print(f"  句子平均长度: {avg_length:.1f}字")
                # 将句子添加到总列表中
                for sentence_data in sentences:
                    all_sentences.append({
                        'type': rhetoric['name'],
                        'sentence': sentence_data.get('sentence', ''),
                        'explanation': sentence_data.get('explanation', '')
                    })
                
                processed_count += 1
            else:
                print(f"生成句子失败")
        
        # 保存结果
        output_file = 'demo.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_sentences, f, ensure_ascii=False, indent=2)
        
        print(f"成功处理 {processed_count} 种修辞")
        print(f"总共生成 {len(all_sentences)} 个句子")

    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
    except Exception as e:
        print(f"程序运行错误: {e}")

if __name__ == "__main__":
    main()
